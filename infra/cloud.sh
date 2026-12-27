#!/bin/bash
# Runs the Google Cloud setup. Usage: infra/cloud.sh plan | up | check | down
#   plan   shows what would be created and creates nothing
#   up     creates everything (it asks for "yes" first)
#   check  runs the live checks and saves the evidence in reports/cloud_checks.json
#   down   deletes everything (it asks for "yes" first) and lists what is left
set -euo pipefail
cd "$(dirname "$0")/.."

setting() { sed -n "s/^$1=//p" .env | tr -d '"' ; }
export TF_VAR_project="$(setting GOOGLE_CLOUD_PROJECT)"
export TF_VAR_viewer="user:$(gcloud config get-value account 2>/dev/null)"
export TF_VAR_data="$PWD/data/prepared/cloud"
REGION=us-central1
REPO="$REGION-docker.pkg.dev/$TF_VAR_project/disruption-replay"
export TF_VAR_image="$REPO/app:none"
PYTHON=.venv/bin/python
tf() { terraform -chdir=infra "$@"; }
cloud() { gcloud --project="$TF_VAR_project" --quiet "$@"; }

prepare() {
  [ -f "$TF_VAR_data/flights.csv.gz" ] || $PYTHON -m disruption_replay.cloud_data "$TF_VAR_data"
  tf init -input=false >/dev/null
}

current_image() {
  local digest
  digest=$(cloud artifacts docker images list "$REPO" --sort-by=~UPDATE_TIME --limit=1 --format='value(version)' 2>/dev/null || true)
  [ -z "$digest" ] || export TF_VAR_image="$REPO/app@$digest"
}

case "${1:-}" in
  plan)
    prepare
    tf plan -input=false -lock=false
    ;;
  up)
    prepare
    tf apply -target=google_artifact_registry_repository_iam_member.build_store \
      -target=google_storage_bucket_iam_member.build_read -target=google_project_iam_member.build_log "${@:2}"
    cloud builds submit . --region="$REGION" --config=infra/cloudbuild.yaml --substitutions="_IMAGE=$REPO/app:latest" \
      --gcs-source-staging-dir="gs://$(tf output -raw bucket)/source" \
      --service-account="projects/$TF_VAR_project/serviceAccounts/disruption-replay-build@$TF_VAR_project.iam.gserviceaccount.com"
    current_image
    tf apply "${@:2}"
    ;;
  check)
    $PYTHON infra/check.py "$TF_VAR_project" "$REGION" "$(tf output -raw url)"
    ;;
  down)
    prepare
    current_image
    tf destroy "${@:2}"
    echo "What is left in the project (each list must be empty):"
    for list in "run services list" "run jobs list" "artifacts repositories list" "storage buckets list" "iam service-accounts list"; do
      echo "== $list"
      cloud $list --format='value(name)' 2>&1 | grep -i disruption-replay || echo "nothing"
    done
    echo "== bigquery datasets"
    bq --project_id="$TF_VAR_project" ls 2>&1 | grep -i disruption_replay || echo "nothing"
    ;;
  *)
    echo "Usage: infra/cloud.sh plan | up | check | down"
    exit 1
    ;;
esac
