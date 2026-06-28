PYTHON ?= python3

.PHONY: install download inventory ue-crosses stress manual-compare demo clean-generated

install:
	$(PYTHON) -m pip install -r requirements.txt

download:
	bash scripts/download_forms.sh

inventory:
	$(PYTHON) scripts/analyze_forms.py data/forms --out data/results/form_inventory.json --markdown data/results/form_inventory.md

ue-crosses:
	$(PYTHON) scripts/fill_full_fake.py --form ue_k12
	$(PYTHON) scripts/apply_cross_appearance.py data/results/ue_k12_full_fake_filled.pdf edited_with_system/ue_k12_liability_system_filled.pdf --report edited_with_system/ue_k12_liability_system_filled.cross_report.json
	$(PYTHON) scripts/render_pdf.py edited_with_system/ue_k12_liability_system_filled.pdf edited_with_system/renders/ue_k12 --prefix ue_k12_liability_system_filled_crosses --zoom 1.25

stress:
	$(PYTHON) scripts/fill_us_risk_stress.py --out edited_with_system/us_risk_wc_supplemental_stress_system_filled.pdf --render

manual-compare:
	$(PYTHON) scripts/fill_full_fake.py --form all
	$(PYTHON) scripts/manual_stamp_fake.py --form all --out-dir data/results/manual_stamp --zoom 1.25

demo: inventory ue-crosses stress

clean-generated:
	rm -rf data/results edited_with_system edited_manually review

