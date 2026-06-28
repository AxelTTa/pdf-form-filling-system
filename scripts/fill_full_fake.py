#!/usr/bin/env python3
import argparse
import json
import urllib.parse
from pathlib import Path

import fitz


FORMS = {
    "pa_dot": {
        "pdf": Path("data/forms/pa_dot_self_insurance_application.pdf"),
        "out": Path("data/results/pa_dot_full_fake_filled.pdf"),
    },
    "ue_k12": {
        "pdf": Path("data/forms/ue_public_k12_liability_application.pdf"),
        "out": Path("data/results/ue_k12_full_fake_filled.pdf"),
    },
}


def decode_state(value: str | None) -> str:
    return urllib.parse.unquote(value or "").replace("#20", " ")


def button_on_values(widget) -> list[str]:
    states = widget.button_states() or {}
    values = []
    for state_list in states.values():
        if not state_list:
            continue
        for value in state_list:
            if value and value != "Off" and value not in values:
                values.append(value)
    return values


def match_on_value(widget, wanted: str | bool | None = None) -> str | None:
    values = button_on_values(widget)
    if not values:
        return None
    if wanted is True:
        return values[0]
    if wanted in (False, None):
        return None
    wanted_norm = decode_state(str(wanted)).lower()
    for value in values:
        if decode_state(value).lower() == wanted_norm:
            return value
    return values[0]


def pa_dot_value(name: str) -> str:
    values = {
        "User Company Name": "Acme Rail & Transit Services LLC",
        "User Address 1": "123 Market Street, Suite 400",
        "User company Address 2": "San Francisco",
        "User's State": "CA",
        "User's Zip": "94105",
        "USER FID": "12-3456789",
        "User Company Formation date": "04/12/2018",
        "Contact for SelfInsurance Application": "Jordan Lee",
        "Application Contact Phone": "(415) 555-0198",
        "Contact for Highway Work Permits": "Morgan Patel",
        "Phone_2": "(415) 555-0142",
        "SI Administrator Name": "Riley Chen",
        "SI Administrator Address 1": "500 Mission Street",
        "SI Administrator address 2": "San Francisco",
        "SI Administrator State": "CA",
        "SI Administrator Zip Code": "94105",
        "SI Administrator Phone Number": "(415) 555-0164",
        "SI Administrator's Mobile Phone Number": "(415) 555-0188",
        "SI Administrator Email": "riley.chen@example.com",
        "List type of insurance coverage": "Public liability and property damage self-insurance",
        "User currently operating as a selfinsurer": "Yes",
        "SI How long": "3 years",
        "Do you have a claims department": "Yes",
        "Claims department for investigating If not how": "Internal risk team plus independent adjuster",
        "Do you have a reserve fund set up for accident claims": "Yes",
        "Do you have a reserve fund set up": "Outstanding liability based on actuarial review and claim history",
        "If so under what caption does it appear on your financial statement": "Self-insurance claim reserve",
        "What basis is used for determining reserve requirements": "Five-year loss history and actuarial estimate",
        "Number of accidents in the last five years": "2",
        "Provide the year whether the injury involved was personal injury or property damage": "2023 property damage; 2025 minor property damage",
        "Number of Personal Injury Claims": "0",
        "Personal injury claim 5 year list": "None",
        "Number property damage claims": "2",
        "Property damage claim listed": "2023 $8,500 paid; 2025 $4,200 paid",
        "Number of accidents - no claims": "1",
        "Total payments on claims in the last five years": "$12,700 property damage; $0 personal injury",
        "Reserves for pending claims": "$25,000 property damage reserve; $0 personal injury reserve",
        "Open judgements": "No",
        "Open judgments": "0 open judgments; $0 total",
        "Is your company selfinsured under any other phase of its business": "No",
        "Amount of self insurance before excess insurance": "$250,000",
        "Names - addresses company accounts": "Example Bank, 100 Main St, San Francisco, CA 94105",
        "Insurance on inventories": "Commercial property policy, $2,000,000 limit",
        "Financial Statement": "Fake audited statements for 2021-2025 attached",
        "List the names and titles of officers or partners of the company": "Alex Rivera, CEO; Priya Shah, CFO; Jordan Lee, Risk Manager",
        "SI Subsidiaries": "No",
        "SI Subs 2": "N/A",
        "About Business": "Railroad right-of-way maintenance, inspection, and transit consulting. FAKE TEST DATA ONLY.",
    }
    return values.get(name, "FAKE TEST DATA")


def ue_text_value(name: str, page: int) -> str:
    exact = {
        "Person to Contact": "Jordan Lee",
        "License Number": "CA-TEST-12345",
        "School District Name": "Acme Unified School District",
        "School District": "Acme Unified School District",
        "Name": "Jordan Lee",
        "Title": "Risk Manager",
        "Date": "06/28/2026",
        "1 Annual operating budget": "$42,000,000",
        "2 Total average daily attendance": "5,250",
        "3 Total number of all employees including teachers": "620",
        "4 Total number of teachers": "410",
        "5 Approximate number of annual volunteers": "180",
        "If YES indicate the number of boarding schools and provide web site and details for each of these operations": "N/A - no dormitories or boarding schools",
        "Has any similar insurance been declined canceled or nonrenewed in the past six years? If YES please explain:": "N/A - no declinations, cancellations, or non-renewals",
        "LimitsPublic School Liability  PSL General Liability and Auto Liability": "$1,000,000 / $3,000,000",
        "RetentionPublic School Liability  PSL General Liability and Auto Liability": "$25,000",
        "Effective DatesPublic School Liability  PSL General Liability and Auto Liability": "07/01/2026 - 07/01/2027",
        "LimitsSchool Board Legal Liability  SBL Educators Employment Practices DO": "$1,000,000 / $2,000,000",
        "RetentionSchool Board Legal Liability  SBL Educators Employment Practices DO": "$25,000",
        "Effective DatesSchool Board Legal Liability  SBL Educators Employment Practices DO": "07/01/2026 - 07/01/2027",
        "Special enhancements requested": "Cyber liability endorsement review; FAKE TEST DATA ONLY",
        # These UE field names do not match their visual row order in the PDF.
        # Values below are assigned to make the rendered rows read correctly.
        "Q1 Auto Liability - Passenger vans and small chassis conversion buses": "24",
        "Q1 Auto Liability - Owned school buses": "15",
        "Q1 Auto Liability - All power units other than buses": "8",
        "Q1 Auto Liability - Contracted school buses": "12",
        "Q2 Auto Liability - Explain risk transfer methods for contracted bus services": "Contracts require indemnity, additional insured status, and $1M auto liability limits.",
        "Q4 Auto Liability - Other (describe):": "Utility carts for campus maintenance",
        "Q5 Auto Liability - MVR checked for certain vehicle types (describe):": "N/A - all MVRs checked",
        "Q5 Auto Liability - Method - Other (describe):": "N/A",
        "Q5 Auto Liability - Frequency - Other (describe):": "N/A",
        "Q2 Employment Policies - If  NO please outline the current policies for disseminating these materials": "N/A - policies are disseminated to all new employees.",
        "Q3 Employment Policies - Other (describe):": "HRIS acknowledgement record",
        "Each department or division affected": "N/A - no reductions in force",
        "Comments": "FAKE TEST DATA ONLY - not for submission, underwriting, or signature.",
    }
    if name in exact:
        return exact[name]

    row_values = {
        "Row1": {
            "Name of Insurer": "Civic Mutual",
            "Eff Dates": "07/01/2025-07/01/2026",
            "Lines of Coverage": "GL/Auto",
            "Limits": "$1M/$3M",
            "Retention": "$25K",
            "Premium": "$180K",
            "Department division or affiliate affected": "N/A",
            "Date of Change": "N/A",
            "Number of faculty affected": "0",
            "Number of staff/administrators affected": "0",
            "Reason for reduction in force": "N/A",
        },
        "Row2": {
            "Name of Insurer": "Harbor Casualty",
            "Eff Dates": "07/01/2024-07/01/2025",
            "Lines of Coverage": "SBL/EPL",
            "Limits": "$1M/$2M",
            "Retention": "$25K",
            "Premium": "$95K",
            "Department division or affiliate affected": "N/A",
            "Date of Change": "N/A",
            "Number of faculty affected": "0",
            "Number of staff/administrators affected": "0",
            "Reason for reduction in force": "N/A",
        },
        "Row3": {
            "Name of Insurer": "Metro Risk RRG",
            "Eff Dates": "07/01/2023-07/01/2024",
            "Lines of Coverage": "Umbrella",
            "Limits": "$5M",
            "Retention": "$0",
            "Premium": "$70K",
            "Department division or affiliate affected": "N/A",
            "Date of Change": "N/A",
            "Number of faculty affected": "0",
            "Number of staff/administrators affected": "0",
            "Reason for reduction in force": "N/A",
        },
        "Row4": {
            "Name of Insurer": "N/A",
            "Eff Dates": "N/A",
            "Lines of Coverage": "N/A",
            "Limits": "N/A",
            "Retention": "N/A",
            "Premium": "N/A",
        },
    }
    for row, values in row_values.items():
        if row in name:
            for prefix, value in values.items():
                if name.startswith(prefix):
                    return value

    if name in {"Address 1", "Address 2", "City", "State", "Zip", "Zipcode", "Phone Number", "Email"}:
        return {
            "Address 1": "123 Market Street",
            "Address 2": "Suite 400",
            "City": "San Francisco",
            "State": "CA",
            "Zip": "94105",
            "Zipcode": "94105",
            "Phone Number": "(415) 555-0198",
            "Email": "jordan.lee@example.com",
        }[name]

    if "Other" in name or "explain" in name.lower() or "describe" in name.lower():
        return "N/A - fake test data"
    if "Number" in name:
        return "0"
    if "Date" in name:
        return "06/28/2026"
    return "FAKE TEST DATA"


def checkbox_value(name: str) -> bool:
    false_markers = [
        "no prior coverage",
        "Other",
        "Passenger vehicles seating 15 or more",
    ]
    return not any(marker.lower() in name.lower() for marker in false_markers)


def radio_desired(name: str) -> str:
    low = name.lower()
    no_markers = [
        "dorms",
        "boarding schools",
        "declined",
        "canceled",
        "non-renewed",
        "nonrenewed",
        "pools open to public",
        "stadiums with seating capacity greater than 3,000",
        "reductions in the past 12 months",
        "under consideration",
        "row 1",
        "row 2",
        "row 3",
    ]
    if "method" in low and "mvr" in low:
        return "All MVRs checked"
    if "frequency" in low:
        return "Every Year"
    if any(marker in low for marker in no_markers):
        return "No"
    return "Yes"


def fill_form(form: str, output: Path | None = None) -> dict:
    if form not in FORMS:
        raise ValueError(f"Unknown form: {form}")
    source = FORMS[form]["pdf"]
    output = output or FORMS[form]["out"]
    doc = fitz.open(source)

    changes = []
    skipped = []
    for page_index, page in enumerate(doc):
        for widget in page.widgets() or []:
            name = widget.field_name or ""
            field_type = widget.field_type_string
            before = widget.field_value
            if field_type == "Text":
                widget.field_value = pa_dot_value(name) if form == "pa_dot" else ue_text_value(name, page_index + 1)
                widget.update()
            elif field_type == "CheckBox":
                checked = checkbox_value(name)
                widget.field_value = match_on_value(widget, True) if checked else "Off"
                widget.update()
            elif field_type == "RadioButton":
                desired = radio_desired(name)
                selected = match_on_value(widget, desired)
                if selected and decode_state(selected).lower() == desired.lower():
                    widget.field_value = selected
                    widget.update()
                else:
                    skipped.append(
                        {
                            "page": page_index + 1,
                            "field": name,
                            "type": field_type,
                            "reason": f"radio option for {desired!r} not on this widget",
                            "options": [decode_state(v) for v in button_on_values(widget)],
                        }
                    )
                    continue
            elif field_type == "Signature":
                skipped.append(
                    {
                        "page": page_index + 1,
                        "field": name,
                        "type": field_type,
                        "reason": "left unsigned intentionally",
                    }
                )
                continue
            else:
                skipped.append(
                    {
                        "page": page_index + 1,
                        "field": name,
                        "type": field_type,
                        "reason": "unsupported widget type",
                    }
                )
                continue

            changes.append(
                {
                    "page": page_index + 1,
                    "field": name,
                    "type": field_type,
                    "before": before,
                    "after": widget.field_value,
                }
            )

    output.parent.mkdir(parents=True, exist_ok=True)
    doc.save(output, garbage=4, deflate=True)
    doc.close()
    return {"source": str(source), "output": str(output), "changes": changes, "skipped": skipped}


def render_pages(pdf: Path, stem: Path, pages: int | None = None) -> list[str]:
    doc = fitz.open(pdf)
    outputs = []
    page_count = doc.page_count if pages is None else min(pages, doc.page_count)
    for page_index in range(page_count):
        pix = doc[page_index].get_pixmap(matrix=fitz.Matrix(1.25, 1.25), alpha=False)
        out = stem.with_name(f"{stem.name}_page{page_index + 1}.png")
        pix.save(out)
        outputs.append(str(out))
    doc.close()
    return outputs


def count_unfilled(pdf: Path) -> dict:
    doc = fitz.open(pdf)
    empty = []
    for page_index, page in enumerate(doc):
        for widget in page.widgets() or []:
            if widget.field_type_string == "Signature":
                continue
            value = widget.field_value
            if value in ("", None):
                empty.append(
                    {
                        "page": page_index + 1,
                        "field": widget.field_name,
                        "type": widget.field_type_string,
                    }
                )
    doc.close()
    return {"empty_non_signature_widgets": empty, "empty_count": len(empty)}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--form", choices=sorted(FORMS) + ["all"], default="all")
    parser.add_argument("--out", type=Path, help="Only valid when --form is not all")
    parser.add_argument("--render", action="store_true")
    args = parser.parse_args()

    forms = sorted(FORMS) if args.form == "all" else [args.form]
    summaries = []
    for form in forms:
        result = fill_form(form, args.out if len(forms) == 1 else None)
        output = Path(result["output"])
        result.update(count_unfilled(output))
        if args.render:
            result["rendered_pages"] = render_pages(output, output.with_suffix(""))
        report = output.with_suffix(".json")
        report.write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(f"{form}: wrote {output} and {report}")
        print(f"  changed={len(result['changes'])} skipped={len(result['skipped'])} empty_non_signature={result['empty_count']}")
        summaries.append(result)
    return 0 if all(item["empty_count"] == 0 for item in summaries) else 1


if __name__ == "__main__":
    raise SystemExit(main())
