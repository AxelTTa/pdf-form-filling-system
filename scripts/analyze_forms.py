#!/usr/bin/env python3
import argparse
import json
from collections import Counter
from pathlib import Path

import fitz
from pypdf import PdfReader


def safe_pdfinfo(path: Path) -> dict:
    reader = PdfReader(str(path))
    fields = reader.get_fields() or {}
    root = reader.trailer.get("/Root", {})
    acroform = root.get("/AcroForm")
    has_xfa = bool(acroform and acroform.get("/XFA"))
    return {
        "pages": len(reader.pages),
        "encrypted": bool(reader.is_encrypted),
        "pypdf_field_count": len(fields),
        "has_acroform": bool(acroform),
        "has_xfa": has_xfa,
    }


def on_values(widget) -> list[str]:
    try:
        states = widget.button_states() or {}
    except Exception:
        return []
    values = []
    for state_list in states.values():
        for value in state_list:
            if value and value != "Off" and value not in values:
                values.append(value)
    return values


def analyze_pdf(path: Path) -> dict:
    base = {"file": path.name, "path": str(path)}
    try:
        base.update(safe_pdfinfo(path))
    except Exception as exc:
        base["pypdf_error"] = repr(exc)

    doc = fitz.open(path)
    widgets = []
    type_counts = Counter()
    for page_index, page in enumerate(doc):
        for widget in page.widgets() or []:
            type_counts[widget.field_type_string] += 1
            if len(widgets) < 40:
                widgets.append(
                    {
                        "page": page_index + 1,
                        "name": widget.field_name,
                        "type": widget.field_type_string,
                        "value": widget.field_value,
                        "rect": [round(v, 3) for v in widget.rect],
                        "on_values": on_values(widget),
                    }
                )
    base.update(
        {
            "fitz_pages": doc.page_count,
            "fitz_widget_count": sum(type_counts.values()),
            "fitz_widget_types": dict(sorted(type_counts.items())),
            "sample_widgets": widgets,
        }
    )
    return base


def markdown_report(inventory: list[dict]) -> str:
    lines = [
        "# PDF Form Inventory",
        "",
        "| File | Pages | Form | XFA | Encrypted | Widgets | Types |",
        "| --- | ---: | --- | --- | --- | ---: | --- |",
    ]
    for item in inventory:
        types = ", ".join(f"{k}:{v}" for k, v in item.get("fitz_widget_types", {}).items())
        lines.append(
            "| {file} | {pages} | {form} | {xfa} | {encrypted} | {widgets} | {types} |".format(
                file=item["file"],
                pages=item.get("pages", item.get("fitz_pages", "")),
                form="yes" if item.get("has_acroform") else "no",
                xfa="yes" if item.get("has_xfa") else "no",
                encrypted="yes" if item.get("encrypted") else "no",
                widgets=item.get("fitz_widget_count", 0),
                types=types,
            )
        )
    lines.append("")
    lines.append("## Notes")
    lines.append("")
    lines.append("- AcroForm PDFs are best suited for deterministic field filling.")
    lines.append("- XFA/encrypted PDFs are compatibility edge cases and should be preflighted before AI editing.")
    lines.append("- Checkboxes/radio buttons use PDF appearance/export names, not plain booleans.")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path, help="PDF file or directory")
    parser.add_argument("--out", type=Path, default=Path("data/results/form_inventory.json"))
    parser.add_argument("--markdown", type=Path, default=Path("data/results/form_inventory.md"))
    args = parser.parse_args()

    paths = [args.input] if args.input.is_file() else sorted(args.input.glob("*.pdf"))
    inventory = [analyze_pdf(path) for path in paths]

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(inventory, indent=2), encoding="utf-8")
    args.markdown.write_text(markdown_report(inventory), encoding="utf-8")

    print(f"Wrote {args.out}")
    print(f"Wrote {args.markdown}")
    for item in inventory:
        print(
            f"{item['file']}: pages={item.get('pages')} widgets={item.get('fitz_widget_count')} "
            f"types={item.get('fitz_widget_types')} xfa={item.get('has_xfa')} encrypted={item.get('encrypted')}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
