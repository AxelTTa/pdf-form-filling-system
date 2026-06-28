#!/usr/bin/env bash
set -euo pipefail

mkdir -p data/forms

curl -L --fail --retry 2 --retry-delay 2 \
  -o data/forms/chubb_primary_commercial_liability_fillable.pdf \
  'https://www.chubb.com/content/dam/chubb-sites/chubb-com/us-en/business-insurance/railroad-liability/documents/pdf/rra-3000-03-13-primary-commercial-liability-insurance-application-b_fillable.pdf'

curl -L --fail --retry 2 --retry-delay 2 \
  -o data/forms/alliant_gl_application_fillable_2024.pdf \
  'https://alliant.com/media/05fcdxkf/gl-application_-ata-fillable-application_-062024.pdf'

curl -L --fail --retry 2 --retry-delay 2 \
  -o data/forms/us_risk_wc_supplemental_application.pdf \
  'https://www.usrisk.com/siteassets/documents/forms-and-applications/wc/us-risk-wc-supplemental-application.pdf'

curl -L --fail --retry 2 --retry-delay 2 \
  -o data/forms/ue_public_k12_liability_application.pdf \
  'https://www.ue.org/globalassets/working-with-you/for-brokers/applications/public-k12-application.pdf'

curl -L --fail --retry 2 --retry-delay 2 \
  -o data/forms/pa_dot_self_insurance_application.pdf \
  'https://www.pa.gov/content/dam/copapwp-pagov/en/penndot/documents/public/pubsforms/forms/m-4902appsi.pdf'

curl -L --fail --retry 2 --retry-delay 2 \
  -o data/forms/firstchoice_acord125_commercial_application.pdf \
  'https://www.firstchoiceii.com/pdf/Acord125CommInsApp.pdf'
