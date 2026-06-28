#!/usr/bin/env python3
import argparse
import json
import random
import subprocess
import sys
from pathlib import Path

import fitz


SOURCE = Path("data/forms/us_risk_wc_supplemental_application.pdf")
DEFAULT_OUTPUT = Path("edited_with_system/us_risk_wc_supplemental_stress_system_filled.pdf")


TEXT_VALUES = [
    "Acme Rail & Transit Services LLC",
    "Jordan Lee",
    "123 Market Street, Suite 400",
    "San Francisco, CA 94105",
    "(415) 555-0198",
    "jordan.lee@example.com",
    "07/01/2026",
    "07/01/2027",
    "$1,250,000",
    "$42,000",
    "12-3456789",
    "CA-TEST-77821",
    "Workers compensation and employer liability",
    "Class code 3724 - shop operations",
    "Class code 8810 - clerical office",
    "FAKE TEST DATA ONLY",
    "No known losses except fabricated stress-test rows",
    "Safety program reviewed quarterly with written procedures",
    "Payroll estimate: $8,750,000",
    "Locations: CA, NV, OR, AZ",
    "Broker: Test Risk Advisors",
    "Experience mod: 0.92",
    "Prior carrier: Example Casualty Company",
    "Claims administrator: Fictional Claims TPA",
    "N/A - random stress-test answer",
]


def on_value(widget) -> str | None:
    states = widget.button_states() or {}
    values = []
    for state_list in states.values():
        if not state_list:
            continue
        for value in state_list:
            if value and value != "Off" and value not in values:
                values.append(value)
    return values[0] if values else None


def random_text(index: int, field_name: str, rng: random.Random) -> str:
    # Mix plausible values, random suffixes, and deliberately long-ish strings to stress field sizing.
    base = TEXT_VALUES[index % len(TEXT_VALUES)]
    if index % 17 == 0:
        return f"{base}; additional fabricated underwriting note {rng.randint(1000, 9999)}"
    if index % 11 == 0:
        return f"{rng.randint(1, 999):03d}-{rng.randint(10, 99)}-{rng.randint(1000, 9999)}"
    if index % 7 == 0:
        return f"${rng.randint(10, 950) * 1000:,}"
    if field_name.lower().startswith("text"):
        return f"{base} #{index:03d}"
    return base


def fill_pdf(output: Path, seed: int) -> dict:
    rng = random.Random(seed)
    doc = fitz.open(SOURCE)
    changes = []
    skipped = []
    text_index = 0
    check_index = 0

    for page_index, page in enumerate(doc):
        for widget in page.widgets() or []:
            name = widget.field_name or ""
            kind = widget.field_type_string
            before = widget.field_value
            if kind == "Text":
                value = random_text(text_index, name, rng)
                widget.field_value = value
                widget.update()
                changes.append({"page": page_index + 1, "field": name, "type": kind, "before": before, "after": value})
                text_index += 1
            elif kind == "CheckBox":
                value = on_value(widget)
                if value:
                    # Deliberately mark every checkbox to stress dense appearance rendering.
                    widget.field_value = value
                    widget.update()
                    changes.append({"page": page_index + 1, "field": name, "type": kind, "before": before, "after": value})
                else:
                    skipped.append({"page": page_index + 1, "field": name, "type": kind, "reason": "no on state"})
                check_index += 1
            elif kind == "Signature":
                skipped.append({"page": page_index + 1, "field": name, "type": kind, "reason": "left unsigned"})
            else:
                skipped.append({"page": page_index + 1, "field": name, "type": kind, "reason": "unsupported widget"})

    output.parent.mkdir(parents=True, exist_ok=True)
    tmp = output.with_name(output.stem + ".before_crosses.pdf")
    doc.save(tmp, garbage=4, deflate=True)
    doc.close()

    # Replace all selected button appearances with X marks while preserving field values.
    subprocess.run(
        [sys.executable, "scripts/apply_cross_appearance.py", str(tmp), str(output), "--report", str(output.with_suffix(".cross_report.json"))],
        check=True,
    )

    return {
        "source": str(SOURCE),
        "before_crosses": str(tmp),
        "output": str(output),
        "seed": seed,
        "changes": changes,
        "skipped": skipped,
        "text_fields_filled": text_index,
        "checkboxes_seen": check_index,
    }


def render_pages(pdf: Path, out_dir: Path, prefix: str, zoom: float = 1.0) -> list[str]:
    doc = fitz.open(pdf)
    outputs = []
    out_dir.mkdir(parents=True, exist_ok=True)
    for page_index in range(doc.page_count):
        pix = doc[page_index].get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False, annots=True)
        out = out_dir / f"{prefix}_page{page_index + 1}.png"
        pix.save(out)
        outputs.append(str(out))
    doc.close()
    return outputs


def verify(pdf: Path) -> dict:
    doc = fitz.open(pdf)
    total = empty = 0
    types = {}
    for page in doc:
        for widget in page.widgets() or []:
            total += 1
            types[widget.field_type_string] = types.get(widget.field_type_string, 0) + 1
            if widget.field_type_string != "Signature" and widget.field_value in ("", None):
                empty += 1
    doc.close()
    return {"widgets": total, "types": types, "empty_non_signature": empty}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--seed", type=int, default=20260628)
    parser.add_argument("--render", action="store_true")
    args = parser.parse_args()

    result = fill_pdf(args.out, args.seed)
    result["verification"] = verify(args.out)
    if args.render:
        result["renders"] = render_pages(args.out, args.out.parent / "renders", args.out.stem)

    report = args.out.with_suffix(".json")
    report.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Wrote {args.out}")
    print(f"Wrote {report}")
    print(json.dumps(result["verification"], indent=2))
    return 0 if result["verification"]["empty_non_signature"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
