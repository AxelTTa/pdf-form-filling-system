#!/usr/bin/env python3
import argparse
import csv
import json
import math
import sys
from pathlib import Path

import fitz
from PIL import Image, ImageChops, ImageDraw, ImageStat

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from fill_full_fake import (  # noqa: E402
    FORMS,
    button_on_values,
    checkbox_value,
    decode_state,
    pa_dot_value,
    radio_desired,
    ue_text_value,
)


FORMFILLED = {
    "pa_dot": Path("data/results/pa_dot_full_fake_filled.pdf"),
    "ue_k12": Path("data/results/ue_k12_full_fake_filled.pdf"),
}


def normalized_on_values(widget) -> list[str]:
    return [decode_state(value).lower() for value in button_on_values(widget)]


def should_mark_radio(widget) -> bool:
    desired = radio_desired(widget.field_name or "")
    return desired.lower() in normalized_on_values(widget)


def should_mark_checkbox(widget) -> bool:
    return checkbox_value(widget.field_name or "")


def text_for_widget(form: str, widget, page_number: int) -> str:
    name = widget.field_name or ""
    if form == "pa_dot":
        return pa_dot_value(name)
    return ue_text_value(name, page_number)


def fit_font_size(text: str, rect: fitz.Rect) -> float:
    # Simple, deterministic sizing. This intentionally avoids AcroForm appearance generation.
    text = text or ""
    if not text:
        return 6
    height = max(rect.height, 4)
    width = max(rect.width, 8)
    size = min(10.5, max(4.5, height * 0.65))
    longest = max((len(line) for line in text.splitlines()), default=len(text))
    while size > 4.5 and longest * size * 0.52 > width:
        size -= 0.5
    return round(size, 1)


def inset_rect(rect: fitz.Rect, amount: float = 1.5) -> fitz.Rect:
    return fitz.Rect(rect.x0 + amount, rect.y0 + amount, rect.x1 - amount, rect.y1 - amount)


def add_text_stamp(page, rect: fitz.Rect, text: str) -> None:
    target = inset_rect(rect, 1.25)
    fontsize = fit_font_size(text, target)
    annot = page.add_freetext_annot(
        target,
        text,
        fontsize=fontsize,
        fontname="Helv",
        text_color=(0, 0, 0),
        fill_color=None,
        border_color=None,
        border_width=0,
    )
    annot.update(opacity=1)


def add_x_mark(page, rect: fitz.Rect) -> None:
    r = inset_rect(rect, max(1.0, min(rect.width, rect.height) * 0.18))
    strokes = [
        [(r.x0, r.y0), (r.x1, r.y1)],
        [(r.x0, r.y1), (r.x1, r.y0)],
    ]
    annot = page.add_ink_annot(strokes)
    annot.set_colors(stroke=(0, 0, 0))
    annot.set_border(width=max(0.75, min(rect.width, rect.height) * 0.08))
    annot.set_info(content="manual fake test mark")
    annot.update(opacity=1)


def manual_stamp(form: str, output: Path) -> dict:
    source = FORMS[form]["pdf"]
    doc = fitz.open(source)
    changes = []
    skipped = []

    for page_index, page in enumerate(doc):
        page_number = page_index + 1
        for widget in page.widgets() or []:
            field_type = widget.field_type_string
            name = widget.field_name or ""
            rect = fitz.Rect(widget.rect)

            if field_type == "Text":
                text = text_for_widget(form, widget, page_number)
                add_text_stamp(page, rect, text)
                changes.append({"page": page_number, "field": name, "type": field_type, "value": text})
            elif field_type == "CheckBox":
                if should_mark_checkbox(widget):
                    add_x_mark(page, rect)
                    changes.append({"page": page_number, "field": name, "type": field_type, "value": "marked"})
                else:
                    skipped.append({"page": page_number, "field": name, "type": field_type, "reason": "left unmarked"})
            elif field_type == "RadioButton":
                if should_mark_radio(widget):
                    add_x_mark(page, rect)
                    changes.append(
                        {
                            "page": page_number,
                            "field": name,
                            "type": field_type,
                            "value": radio_desired(name),
                            "widget_options": [decode_state(v) for v in button_on_values(widget)],
                        }
                    )
                else:
                    skipped.append(
                        {
                            "page": page_number,
                            "field": name,
                            "type": field_type,
                            "reason": "unselected radio option",
                            "widget_options": [decode_state(v) for v in button_on_values(widget)],
                        }
                    )
            elif field_type == "Signature":
                skipped.append({"page": page_number, "field": name, "type": field_type, "reason": "left unsigned"})
            else:
                skipped.append({"page": page_number, "field": name, "type": field_type, "reason": "unsupported widget"})

    output.parent.mkdir(parents=True, exist_ok=True)
    doc.save(output, garbage=4, deflate=True)
    doc.close()
    return {"form": form, "source": str(source), "output": str(output), "changes": changes, "skipped": skipped}


def render_page(pdf: Path, page_index: int, zoom: float = 1.25) -> Image.Image:
    doc = fitz.open(pdf)
    page = doc[page_index]
    pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False, annots=True)
    image = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
    doc.close()
    return image


def save_page_renders(form: str, original: Path, formfilled: Path, manual: Path, out_dir: Path, zoom: float) -> list[dict]:
    original_doc = fitz.open(original)
    page_count = original_doc.page_count
    original_doc.close()

    rows = []
    for page_index in range(page_count):
        page = page_index + 1
        original_img = render_page(original, page_index, zoom)
        form_img = render_page(formfilled, page_index, zoom)
        manual_img = render_page(manual, page_index, zoom)

        original_path = out_dir / f"{form}_page{page}_original.png"
        form_path = out_dir / f"{form}_page{page}_acroform_fill.png"
        manual_path = out_dir / f"{form}_page{page}_manual_stamp.png"
        diff_path = out_dir / f"{form}_page{page}_manual_vs_acro_diff.png"
        side_path = out_dir / f"{form}_page{page}_side_by_side.png"

        original_img.save(original_path)
        form_img.save(form_path)
        manual_img.save(manual_path)

        metrics = page_metrics(form_img, manual_img)
        diff_img = diff_overlay(form_img, manual_img)
        diff_img.save(diff_path)
        side_by_side(original_img, form_img, manual_img, diff_img).save(side_path)

        rows.append(
            {
                "form": form,
                "page": page,
                "original_png": str(original_path),
                "acroform_png": str(form_path),
                "manual_png": str(manual_path),
                "diff_png": str(diff_path),
                "side_by_side_png": str(side_path),
                **metrics,
                **{f"original_to_manual_{k}": v for k, v in page_metrics(original_img, manual_img).items()},
                **{f"original_to_acroform_{k}": v for k, v in page_metrics(original_img, form_img).items()},
            }
        )
    return rows


def page_metrics(a: Image.Image, b: Image.Image, threshold: int = 18) -> dict:
    diff = ImageChops.difference(a, b).convert("RGB")
    gray = diff.convert("L")
    mask = gray.point(lambda value: 255 if value > threshold else 0)
    bbox = mask.getbbox()
    changed = sum(1 for value in mask.getdata() if value)
    total = mask.width * mask.height
    stat = ImageStat.Stat(diff)
    rms = math.sqrt(sum(value * value for value in stat.rms) / len(stat.rms))
    return {
        "manual_vs_acro_changed_pixels": changed,
        "manual_vs_acro_changed_pct": round(changed / total * 100, 4),
        "manual_vs_acro_rms": round(rms, 4),
        "manual_vs_acro_bbox": list(bbox) if bbox else None,
    }


def diff_overlay(a: Image.Image, b: Image.Image, threshold: int = 18) -> Image.Image:
    diff = ImageChops.difference(a, b).convert("L")
    mask = diff.point(lambda value: 180 if value > threshold else 0)
    base = a.convert("RGBA")
    red = Image.new("RGBA", a.size, (255, 0, 0, 0))
    red.putalpha(mask)
    return Image.alpha_composite(base, red).convert("RGB")


def add_label(image: Image.Image, label: str) -> Image.Image:
    label_h = 30
    out = Image.new("RGB", (image.width, image.height + label_h), "white")
    out.paste(image, (0, label_h))
    draw = ImageDraw.Draw(out)
    draw.text((10, 8), label, fill=(0, 0, 0))
    return out


def side_by_side(original: Image.Image, formfilled: Image.Image, manual: Image.Image, diff: Image.Image) -> Image.Image:
    panels = [
        add_label(original, "Original"),
        add_label(formfilled, "AcroForm field fill"),
        add_label(manual, "Manual visual stamp"),
        add_label(diff, "Manual vs AcroForm diff (red)"),
    ]
    width = sum(panel.width for panel in panels)
    height = max(panel.height for panel in panels)
    out = Image.new("RGB", (width, height), "white")
    x = 0
    for panel in panels:
        out.paste(panel, (x, 0))
        x += panel.width
    return out


def write_reports(rows: list[dict], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "comparison_metrics.json"
    csv_path = output_dir / "comparison_metrics.csv"
    md_path = output_dir / "comparison_summary.md"

    json_path.write_text(json.dumps(rows, indent=2), encoding="utf-8")

    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    lines = [
        "# Manual Stamp vs AcroForm Fill Comparison",
        "",
        "| Form | Page | Manual vs Acro changed % | RMS | Side by side |",
        "| --- | ---: | ---: | ---: | --- |",
    ]
    for row in rows:
        lines.append(
            f"| {row['form']} | {row['page']} | {row['manual_vs_acro_changed_pct']} | "
            f"{row['manual_vs_acro_rms']} | `{row['side_by_side_png']}` |"
        )
    lines.append("")
    lines.append("Red in the diff panel marks pixels that differ between the AcroForm-filled PDF and the manual-stamped PDF.")
    md_path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--form", choices=sorted(FORMS) + ["all"], default="all")
    parser.add_argument("--out-dir", type=Path, default=Path("data/results/manual_stamp"))
    parser.add_argument("--zoom", type=float, default=1.25)
    args = parser.parse_args()

    forms = sorted(FORMS) if args.form == "all" else [args.form]
    rows = []
    for form in forms:
        if form not in FORMS or form not in FORMFILLED:
            continue
        output_pdf = args.out_dir / f"{form}_manual_stamped.pdf"
        result = manual_stamp(form, output_pdf)
        report_path = output_pdf.with_suffix(".json")
        report_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(f"{form}: wrote {output_pdf} and {report_path}")
        print(f"  manual changes={len(result['changes'])} skipped={len(result['skipped'])}")

        render_dir = args.out_dir / "pages"
        render_dir.mkdir(parents=True, exist_ok=True)
        rows.extend(
            save_page_renders(
                form=form,
                original=FORMS[form]["pdf"],
                formfilled=FORMFILLED[form],
                manual=output_pdf,
                out_dir=render_dir,
                zoom=args.zoom,
            )
        )

    write_reports(rows, args.out_dir)
    print(f"Wrote comparison reports under {args.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
