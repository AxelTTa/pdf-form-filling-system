#!/usr/bin/env python3
import argparse
import json
from pathlib import Path

import pikepdf


def as_name(value) -> str:
    if value is None:
        return ""
    return str(value)


def cross_stream_for_bbox(bbox) -> bytes:
    x0, y0, x1, y1 = [float(v) for v in bbox]
    width = max(1.0, x1 - x0)
    height = max(1.0, y1 - y0)
    pad = max(0.8, min(width, height) * 0.18)
    line_width = max(0.7, min(width, height) * 0.11)
    return (
        "q\n"
        "0 0 0 RG\n"
        "0 0 0 rg\n"
        f"{line_width:.3f} w\n"
        "1 J\n"
        "1 j\n"
        f"{pad:.3f} {pad:.3f} m\n"
        f"{width - pad:.3f} {height - pad:.3f} l\n"
        f"{pad:.3f} {height - pad:.3f} m\n"
        f"{width - pad:.3f} {pad:.3f} l\n"
        "S\n"
        "Q\n"
    ).encode("ascii")


def apply_crosses(input_pdf: Path, output_pdf: Path) -> dict:
    changed = []
    skipped = []
    with pikepdf.open(input_pdf) as pdf:
        for page_index, page in enumerate(pdf.pages):
            for annot in page.get("/Annots", []):
                try:
                    subtype = annot.get("/Subtype")
                    if subtype != pikepdf.Name("/Widget"):
                        continue
                    field_type = annot.get("/FT")
                    if field_type != pikepdf.Name("/Btn"):
                        # Radio buttons often inherit /FT from parent.
                        parent = annot.get("/Parent")
                        field_type = parent.get("/FT") if parent else field_type
                    if field_type != pikepdf.Name("/Btn"):
                        continue

                    state = annot.get("/AS")
                    if state in (None, pikepdf.Name("/Off")):
                        continue
                    ap = annot.get("/AP")
                    normal = ap.get("/N") if ap else None
                    if normal is None:
                        skipped.append({"page": page_index + 1, "reason": "missing /AP /N"})
                        continue

                    stream = None
                    if isinstance(normal, pikepdf.Stream):
                        stream = normal
                    else:
                        stream = normal.get(state)
                    if not isinstance(stream, pikepdf.Stream):
                        skipped.append(
                            {
                                "page": page_index + 1,
                                "state": as_name(state),
                                "reason": "selected appearance stream not found",
                            }
                        )
                        continue

                    bbox = stream.get("/BBox", [0, 0, 9, 9])
                    stream.write(cross_stream_for_bbox(bbox))
                    changed.append(
                        {
                            "page": page_index + 1,
                            "field": str(annot.get("/T") or annot.get("/Parent", {}).get("/T") or ""),
                            "state": as_name(state),
                            "appearance_xref": getattr(stream, "objgen", None),
                        }
                    )
                except Exception as exc:
                    skipped.append({"page": page_index + 1, "reason": repr(exc)})

        output_pdf.parent.mkdir(parents=True, exist_ok=True)
        pdf.save(output_pdf)
    return {"input": str(input_pdf), "output": str(output_pdf), "changed": changed, "skipped": skipped}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()

    result = apply_crosses(args.input, args.output)
    report = args.report or args.output.with_suffix(".cross_report.json")
    report.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Wrote {args.output}")
    print(f"Wrote {report}")
    print(f"changed={len(result['changed'])} skipped={len(result['skipped'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
