# PDF Form Filling System

Local scripts for testing AI-ready PDF form filling on insurance-style forms.

This is **not** an AI product by itself. It is the deterministic PDF engine an AI agent can call after it decides what values belong in the form:

- inspect real PDF AcroForm widgets
- fill text fields, checkboxes, and radio buttons
- preserve actual PDF field values, not just visual overlays
- rewrite selected checkbox/radio appearances as X/cross marks
- render PNG previews for review
- generate JSON reports for verification

No vendor API key is required for the local system.

## Quick Start

```bash
git clone https://github.com/AxelTTa/pdf-form-filling-system.git
cd pdf-form-filling-system

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

make download
make demo
```

Then review:

```text
edited_with_system/ue_k12_liability_system_filled.pdf
edited_with_system/us_risk_wc_supplemental_stress_system_filled.pdf
edited_with_system/renders/
data/results/form_inventory.md
```

## What This System Is

The local system is a small PDF pipeline:

1. `analyze_forms.py` reads field names, widget types, page counts, XFA/encryption flags, and sample widgets.
2. `fill_full_fake.py` fills known sample forms with deterministic fake values.
3. `apply_cross_appearance.py` changes selected button appearance streams so selected boxes render as X marks.
4. `fill_us_risk_stress.py` fills a dense 925-widget workers-comp form as a limit test.
5. `render_pdf.py` renders output PDFs to PNGs so humans/agents can inspect the result.

The key implementation detail: values are written into real PDF fields. This is different from drawing text on top of a PDF.

## Test Corpus

Downloaded files live in `data/forms/`. They are **not committed to this repo**; run `make download`.

| File | Why it is useful |
| --- | --- |
| `chubb_primary_commercial_liability_fillable.pdf` | Commercial liability app with text, checkboxes, radio buttons, and signature field |
| `alliant_gl_application_fillable_2024.pdf` | General liability app with many text fields and yes/no checkboxes |
| `us_risk_wc_supplemental_application.pdf` | Dense workers-comp supplement with hundreds of fields |
| `ue_public_k12_liability_application.pdf` | Long education liability app with radio groups, checkboxes, signature |
| `pa_dot_self_insurance_application.pdf` | Simple text-only self-insurance application, good local baseline |
| `firstchoice_acord125_commercial_application.pdf` | ACORD-style form with XFA/encryption edge cases |

## Common Commands

Analyze all PDFs:

```bash
make inventory
```

Fill the UE K-12 form and force selected boxes/radios to render with X marks:

```bash
make ue-crosses
```

Run the hard 925-widget stress test:

```bash
make stress
```

Compare true field filling vs manual annotation stamping:

```bash
make manual-compare
```

Remove generated PDFs/images/reports:

```bash
make clean-generated
```

## Output Locations

```text
edited_with_system/      final filled PDFs and rendered previews
data/results/            inventories, reports, intermediate demo outputs
data/forms/              downloaded source PDFs
```

## Agent Notes

Claude Code/Codex-style agents should read `AGENTS.md` first.

The fastest useful task for an agent:

```bash
make download
make demo
```

If asked to fill a new form, prefer this flow:

1. Run `scripts/analyze_forms.py`.
2. Inspect widget names/types and rendered pages.
3. Fill real fields with PyMuPDF or a form-aware library.
4. Run `scripts/apply_cross_appearance.py` if X marks are required.
5. Render pages with `scripts/render_pdf.py`.
6. Verify no non-signature fields are unexpectedly empty.

## Reducto

Requires:

```bash
export REDUCTO_API_KEY="..."
```

Run:

```bash
python3 scripts/run_reducto_edit.py \
  --pdf data/forms/chubb_primary_commercial_liability_fillable.pdf \
  --instructions config/reducto_insurance_instructions.txt \
  --out-dir data/results/reducto_chubb
```

This uploads the PDF to Reducto, calls `POST https://platform.reducto.ai/edit`, saves the JSON response, saves any returned `form_schema`, and downloads the edited PDF.

## Anvil

Requires:

```bash
export ANVIL_API_KEY="..."
export ANVIL_TEMPLATE_ID="..."   # Anvil Cast/PDF template ID
```

Anvil is not an arbitrary-PDF editor. First upload one of the PDFs in Anvil's UI as a Standardized Template, publish it, then use that template ID:

```bash
python3 scripts/run_anvil_fill.py \
  --template-id "$ANVIL_TEMPLATE_ID" \
  --payload config/anvil_payload.example.json \
  --out data/results/anvil_filled.pdf
```

The script calls `POST https://app.useanvil.com/api/v1/fill/{pdfTemplateID}.pdf` using Basic auth.

## Agent / MCP Setup

Example MCP configs are in:

- `config/mcp.example.json`
- `config/codex-mcp.example.toml`

Reducto local MCP can read local files after either:

```bash
uvx mcp-server-reducto --login
```

or setting `REDUCTO_API_KEY`.

Anvil MCP is remote and uses OAuth through `https://mcp.useanvil.com`; for local-only MCP clients, the example uses `npx -y mcp-remote https://mcp.useanvil.com`.

## Practical Interpretation

Use Reducto to test the agentic "drop in a form and tell it what to do" workflow.

Use Anvil to test repeatable production infrastructure after a template has been created and published.

For insurance or tax workflows, keep a deterministic field map, source evidence, validation state, review screen, and audit log. Do not let an LLM infer signatures or final filing/submission.

## Licensing / Data

The code is MIT licensed. Downloaded insurance PDFs are third-party documents and are intentionally not committed. `scripts/download_forms.sh` fetches public test PDFs for local experimentation.
