#!/usr/bin/env python3
import argparse
import json
from pathlib import Path

import fitz


PRESETS = {
    "pa_dot": {
        "pdf": "data/forms/pa_dot_self_insurance_application.pdf",
        "fields": {
            "User Company Name": "Acme Rail & Transit Services LLC",
            "User Address 1": "123 Market Street, Suite 400",
            "User company Address 2": "San Francisco",
            "User's State": "CA",
            "User's Zip": "94105",
            "USER FID": "12-3456789",
            "User Company Formation date": "2018-04-12",
            "Contact for SelfInsurance Application": "Jordan Lee",
            "Application Contact Phone": "(415) 555-0198",
            "SI Administrator Email": "jordan.lee@example.com",
        },
        "checkboxes": {},
        "radio": {},
    },
    "ue_k12": {
        "pdf": "data/forms/ue_public_k12_liability_application.pdf",
        "fields": {
            "Person to Contact": "Jordan Lee",
            "Address 1": "123 Market Street",
            "Address 2": "Suite 400",
            "City": "San Francisco",
            "State": "CA",
            "Zip": "94105",
            "Phone Number": "(415) 555-0198",
            "Email": "jordan.lee@example.com",
            "School District Name": "Acme Unified School District",
            "Name": "Jordan Lee",
            "Title": "Risk Manager",
        },
        "checkboxes": {
            "Submitted - recent audited financial statements": True,
            "Submitted - 7 years of current loss runs": True,
            "Check here if no prior coverage has been purchased": False,
        },
        "radio": {
            "Q6 - Does the district include any dorms or boarding schools?": "No",
            "Has similar insurance been declined, canceled, or non-renewed in the past 6 years?": "No",
        },
    },
}


def on_value(widget, preferred: str | None = None) -> str | None:
    states = widget.button_states() or {}
    candidates = []
    for state_list in states.values():
        for value in state_list:
            if value and value != "Off" and value not in candidates:
                candidates.append(value)
    if preferred:
        for value in candidates:
            if value.lower() == preferred.lower():
                return value
    return candidates[0] if candidates else None


def fill_pdf(preset: dict, output: Path) -> dict:
    doc = fitz.open(preset["pdf"])
    changes = []
    misses = []

    pending_text = dict(preset.get("fields", {}))
    pending_checks = dict(preset.get("checkboxes", {}))
    pending_radio = dict(preset.get("radio", {}))

    for page_index, page in enumerate(doc):
        for widget in page.widgets() or []:
            name = widget.field_name
            changed = False
            if name in pending_text and widget.field_type_string == "Text":
                widget.field_value = str(pending_text.pop(name))
                changed = True
            elif name in pending_checks and widget.field_type_string == "CheckBox":
                checked = pending_checks.pop(name)
                widget.field_value = on_value(widget) if checked else "Off"
                changed = True
            elif name in pending_radio and widget.field_type_string == "RadioButton":
                wanted = pending_radio[name]
                state = on_value(widget, wanted)
                if state and state.lower() == wanted.lower():
                    widget.field_value = state
                    pending_radio.pop(name)
                    changed = True
            if changed:
                widget.update()
                changes.append(
                    {
                        "page": page_index + 1,
                        "field": name,
                        "type": widget.field_type_string,
                        "value": widget.field_value,
                    }
                )

    misses.extend({"field": key, "reason": "text field not found"} for key in pending_text)
    misses.extend({"field": key, "reason": "checkbox field not found"} for key in pending_checks)
    misses.extend({"field": key, "reason": "radio option not found"} for key in pending_radio)

    output.parent.mkdir(parents=True, exist_ok=True)
    doc.save(output, garbage=4, deflate=True)
    doc.close()

    return {"output": str(output), "changes": changes, "misses": misses}


def render_first_page(pdf: Path, png: Path) -> None:
    doc = fitz.open(pdf)
    page = doc[0]
    pix = page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5), alpha=False)
    png.parent.mkdir(parents=True, exist_ok=True)
    pix.save(png)
    doc.close()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--preset", choices=sorted(PRESETS), required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--render", action="store_true", help="Render first page PNG before/after")
    args = parser.parse_args()

    preset = PRESETS[args.preset]
    result = fill_pdf(preset, args.out)
    result_path = args.out.with_suffix(".json")
    result_path.write_text(json.dumps(result, indent=2), encoding="utf-8")

    if args.render:
        render_first_page(Path(preset["pdf"]), args.out.with_name(args.out.stem + "_before_page1.png"))
        render_first_page(args.out, args.out.with_name(args.out.stem + "_after_page1.png"))

    print(json.dumps(result, indent=2))
    if result["misses"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
