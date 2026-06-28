#!/usr/bin/env python3
import argparse
from pathlib import Path

import fitz


def render_pdf(pdf: Path, out_dir: Path, prefix: str | None, zoom: float) -> list[Path]:
    doc = fitz.open(pdf)
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = prefix or pdf.stem
    outputs = []
    for page_index in range(doc.page_count):
        pix = doc[page_index].get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False, annots=True)
        out = out_dir / f"{stem}_page{page_index + 1}.png"
        pix.save(out)
        outputs.append(out)
    doc.close()
    return outputs


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("pdf", type=Path)
    parser.add_argument("out_dir", type=Path)
    parser.add_argument("--prefix")
    parser.add_argument("--zoom", type=float, default=1.25)
    args = parser.parse_args()

    outputs = render_pdf(args.pdf, args.out_dir, args.prefix, args.zoom)
    for out in outputs:
        print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
