# Disruption Replay on Google Cloud: one web app behind a Google login, and one BigQuery dataset.
# Use infra/cloud.sh to run this. The $25 budget alert exists already and stays after teardown.

terraform {
  required_version = ">= 1.10"
  required_providers {
    google      = { source = "hashicorp/google", version = "~> 8.12" }
    google-beta = { source = "hashicorp/google-beta", version = "~> 8.12" }
    random      = { source = "hashicorp/random", version = "~> 3.6" }
  }
}

variable "project" { type = string }

variable "viewer" {
  type        = string
  description = "The one Google account that may open the app, for example user:name@example.com"
}

variable "data" {
  type        = string
  description = "Folder with the files from python -m disruption_replay.cloud_data"
}

variable "image" {
  type        = string
  description = "Container image with its digest"
}

variable "region" {
  type    = string
  default = "us-central1"
}

provider "google" {
  project        = var.project
  region         = var.region
  default_labels = { app = "disruption-replay" }
}

provider "google-beta" {
  project = var.project
  region  = var.region
}

locals {
  schemas = jsondecode(file("${path.module}/schemas.json"))
}

resource "google_project_service" "api" {
  for_each = toset(["artifactregistry.googleapis.com", "bigquery.googleapis.com", "cloudbuild.googleapis.com", "cloudresourcemanager.googleapis.com",
  "iam.googleapis.com", "iap.googleapis.com", "run.googleapis.com", "storage.googleapis.com"])
  service            = each.key
  disable_on_destroy = false # Another use of this project may need the same API.
}

# Image

resource "google_artifact_registry_repository" "images" {
  repository_id = "disruption-replay"
  format        = "DOCKER"
  depends_on    = [google_project_service.api]
}

resource "google_service_account" "build" {
  account_id   = "disruption-replay-build"
  display_name = "Disruption Replay image build"
  depends_on   = [google_project_service.api]
}

resource "google_artifact_registry_repository_iam_member" "build_store" {
  repository = google_artifact_registry_repository.images.name
  location   = var.region
  role       = "roles/artifactregistry.writer"
  member     = google_service_account.build.member
}

resource "google_storage_bucket_iam_member" "build_read" {
  bucket = google_storage_bucket.load.name
  role   = "roles/storage.objectViewer"
  member = google_service_account.build.member
}

resource "google_project_iam_member" "build_log" {
  project = var.project
  role    = "roles/logging.logWriter"
  member  = google_service_account.build.member
}

# Data

resource "random_id" "run" {
  byte_length = 4
}

resource "google_storage_bucket" "load" {
  name                        = "disruption-replay-load-${random_id.run.hex}"
  location                    = var.region
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  force_destroy               = true
  depends_on                  = [google_project_service.api]
}

resource "google_storage_bucket_object" "table" {
  for_each = local.schemas
  bucket   = google_storage_bucket.load.name
  name     = "${each.key}.csv.gz"
  source   = "${var.data}/${each.key}.csv.gz"
}

resource "google_bigquery_dataset" "replay" {
  dataset_id                 = "disruption_replay"
  location                   = var.region
  delete_contents_on_destroy = true
  depends_on                 = [google_project_service.api]
}

resource "google_bigquery_table" "table" {
  for_each                 = local.schemas
  dataset_id               = google_bigquery_dataset.replay.dataset_id
  table_id                 = each.key
  schema                   = jsonencode(each.value)
  deletion_protection      = false
  require_partition_filter = each.key != "fleet" ? true : null
  clustering               = each.key == "flights" ? ["carrier"] : null

  dynamic "time_partitioning" {
    for_each = each.key == "flights" ? ["flight_date"] : each.key == "taf" ? ["issued_utc"] : []
    content {
      type  = "DAY"
      field = time_partitioning.value
    }
  }
}

resource "google_bigquery_job" "load" {
  for_each = local.schemas
  job_id   = "load_${each.key}_${random_id.run.hex}"
  location = var.region

  load {
    source_uris       = ["gs://${google_storage_bucket.load.name}/${google_storage_bucket_object.table[each.key].name}"]
    source_format     = "CSV"
    skip_leading_rows = 1
    write_disposition = "WRITE_EMPTY"
    destination_table {
      project_id = var.project
      dataset_id = google_bigquery_dataset.replay.dataset_id
      table_id   = google_bigquery_table.table[each.key].table_id
    }
  }
}

# App. Its account can run queries and read this one dataset. It can do nothing else.

resource "google_service_account" "web" {
  account_id   = "disruption-replay-web"
  display_name = "Disruption Replay web app"
  depends_on   = [google_project_service.api]
}

resource "google_project_iam_member" "web_query" {
  project = var.project
  role    = "roles/bigquery.jobUser"
  member  = google_service_account.web.member
}

resource "google_bigquery_dataset_iam_member" "web_read" {
  dataset_id = google_bigquery_dataset.replay.dataset_id
  role       = "roles/bigquery.dataViewer"
  member     = google_service_account.web.member
}

resource "google_cloud_run_v2_service" "web" {
  name                = "disruption-replay"
  location            = var.region
  deletion_protection = false
  iap_enabled         = true
  ingress             = "INGRESS_TRAFFIC_ALL"

  scaling {
    min_instance_count = 0
    max_instance_count = 1
  }

  template {
    service_account                  = google_service_account.web.email
    timeout                          = "60s"
    max_instance_request_concurrency = 8
    containers {
      image = var.image
      env {
        name  = "BIGQUERY_DATASET"
        value = "${var.project}.${google_bigquery_dataset.replay.dataset_id}"
      }
      resources {
        limits   = { cpu = "1", memory = "1Gi" }
        cpu_idle = true # Pay only while a request runs.
      }
    }
  }
  depends_on = [google_bigquery_job.load, google_bigquery_dataset_iam_member.web_read, google_project_iam_member.web_query]
}

# Login. Identity Aware Proxy calls the app, and only one named person may pass the login.

resource "google_project_service_identity" "iap" {
  provider   = google-beta
  service    = "iap.googleapis.com"
  depends_on = [google_project_service.api]
}

resource "google_cloud_run_v2_service_iam_member" "iap_calls_web" {
  name     = google_cloud_run_v2_service.web.name
  location = var.region
  role     = "roles/run.invoker"
  member   = google_project_service_identity.iap.member
}

resource "google_iap_web_cloud_run_service_iam_member" "viewer" {
  cloud_run_service_name = google_cloud_run_v2_service.web.name
  location               = var.region
  role                   = "roles/iap.httpsResourceAccessor"
  member                 = var.viewer
}

# The checks run as the app's own account, so they prove what that account can and cannot do.

resource "google_cloud_run_v2_job" "check" {
  name                = "disruption-replay-check"
  location            = var.region
  deletion_protection = false

  template {
    template {
      service_account = google_service_account.web.email
      max_retries     = 0
      timeout         = "300s"
      containers {
        image = var.image
        args  = ["-m", "disruption_replay.live_checks"]
        env {
          name  = "BIGQUERY_DATASET"
          value = "${var.project}.${google_bigquery_dataset.replay.dataset_id}"
        }
        resources {
          limits = { cpu = "1", memory = "1Gi" }
        }
      }
    }
  }
  depends_on = [google_bigquery_job.load]
}

output "bucket" {
  value = google_storage_bucket.load.name
}

output "url" {
  value = google_cloud_run_v2_service.web.uri
}
