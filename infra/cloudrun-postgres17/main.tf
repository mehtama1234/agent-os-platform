terraform {
  required_version = ">= 1.6.0"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 6.0"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

locals {
  # Non-root UID:GID baked into the repository Dockerfile and enforced at runtime.
  container_user = "10001:10001"
  # Fail-closed staging/production environment; hosted holds remain active until signed M4 clearance.
  agent_env = var.environment
}

# -----------------------------------------------------------------------------
# Dedicated Least-Privilege Service Accounts (Runtime vs. One-Shot Migrator)
# -----------------------------------------------------------------------------

resource "google_service_account" "api_runtime" {
  account_id   = "${var.service_name}-api"
  display_name = "Agent OS Cloud Run API Runtime (restricted agent_os_app)"
}

resource "google_service_account" "db_migrator" {
  account_id   = "${var.service_name}-migrator"
  display_name = "Agent OS Cloud Run DB Migrator (agent_os_migrator)"
}

# -----------------------------------------------------------------------------
# Secret Manager References (populated out-of-band; zero plaintext in IaC)
# -----------------------------------------------------------------------------

data "google_secret_manager_secret" "database_url" {
  secret_id = var.secret_id_database_url
}

data "google_secret_manager_secret" "migration_database_url" {
  secret_id = var.secret_id_migration_database_url
}

data "google_secret_manager_secret" "app_database_password" {
  secret_id = var.secret_id_app_database_password
}

data "google_secret_manager_secret" "migrator_database_password" {
  secret_id = var.secret_id_migrator_database_password
}

data "google_secret_manager_secret" "agent_tenant_keys" {
  secret_id = var.secret_id_agent_tenant_keys
}

data "google_secret_manager_secret" "citedesk_artifact_key" {
  secret_id = var.secret_id_citedesk_artifact_key
}

data "google_secret_manager_secret" "vaultops_stripe_restricted_key" {
  count     = var.enable_stripe_restricted_key ? 1 : 0
  secret_id = var.secret_id_vaultops_stripe_restricted_key
}

data "google_secret_manager_secret_version" "app_database_password" {
  secret  = data.google_secret_manager_secret.app_database_password.id
  version = "latest"
}

data "google_secret_manager_secret_version" "migrator_database_password" {
  secret  = data.google_secret_manager_secret.migrator_database_password.id
  version = "latest"
}

# Runtime service account accesses only runtime secrets (never migration/admin URLs).
resource "google_secret_manager_secret_iam_member" "api_database_url" {
  secret_id = data.google_secret_manager_secret.database_url.secret_id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.api_runtime.email}"
}

resource "google_secret_manager_secret_iam_member" "api_tenant_keys" {
  secret_id = data.google_secret_manager_secret.agent_tenant_keys.secret_id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.api_runtime.email}"
}

resource "google_secret_manager_secret_iam_member" "api_citedesk_artifact_key" {
  secret_id = data.google_secret_manager_secret.citedesk_artifact_key.secret_id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.api_runtime.email}"
}

resource "google_secret_manager_secret_iam_member" "api_stripe_restricted_key" {
  count     = var.enable_stripe_restricted_key ? 1 : 0
  secret_id = data.google_secret_manager_secret.vaultops_stripe_restricted_key[0].secret_id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.api_runtime.email}"
}

# Migrator service account accesses only migration URL and app role password.
resource "google_secret_manager_secret_iam_member" "migrator_database_url" {
  secret_id = data.google_secret_manager_secret.migration_database_url.secret_id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.db_migrator.email}"
}

resource "google_secret_manager_secret_iam_member" "migrator_app_db_password" {
  secret_id = data.google_secret_manager_secret.app_database_password.secret_id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.db_migrator.email}"
}

# Cloud SQL Client IAM grants for Cloud SQL Auth Proxy unix socket mounts.
resource "google_project_iam_member" "api_cloudsql_client" {
  project = var.project_id
  role    = "roles/cloudsql.client"
  member  = "serviceAccount:${google_service_account.api_runtime.email}"
}

resource "google_project_iam_member" "migrator_cloudsql_client" {
  project = var.project_id
  role    = "roles/cloudsql.client"
  member  = "serviceAccount:${google_service_account.db_migrator.email}"
}

# -----------------------------------------------------------------------------
# Cloud SQL PostgreSQL 17 with TLS Required and Separate Migrator/App Roles
# -----------------------------------------------------------------------------

resource "google_sql_database_instance" "postgres17" {
  name                = var.db_instance_name
  region              = var.region
  database_version    = "POSTGRES_17"
  deletion_protection = true

  settings {
    tier = var.db_tier

    ip_configuration {
      ipv4_enabled = true
      require_ssl  = true
      ssl_mode     = "ENCRYPTED_ONLY"
    }

    backup_configuration {
      enabled                        = true
      point_in_time_recovery_enabled = true
    }

    database_flags {
      name  = "log_connections"
      value = "on"
    }

    database_flags {
      name  = "log_disconnections"
      value = "on"
    }
  }
}

resource "google_sql_database" "agent_os" {
  name     = var.db_name
  instance = google_sql_database_instance.postgres17.name
}

# Schema-owning migration role used solely by scripts/db_migrate.py.
resource "google_sql_user" "agent_os_migrator" {
  name     = var.migrator_db_user
  instance = google_sql_database_instance.postgres17.name
  password = data.google_secret_manager_secret_version.migrator_database_password.secret_data

  lifecycle {
    ignore_changes = [password]
  }
}

# Restricted runtime role; scripts/db_migrate.py enforces NOSUPERUSER, NOBYPASSRLS,
# NOINHERIT, zero role memberships, and forced PostgreSQL RLS on tenant tables.
resource "google_sql_user" "agent_os_app" {
  name     = var.app_db_user
  instance = google_sql_database_instance.postgres17.name
  password = data.google_secret_manager_secret_version.app_database_password.secret_data

  lifecycle {
    ignore_changes = [password]
  }
}

# -----------------------------------------------------------------------------
# Cloud Run v2 One-Shot Migration Job (agent_os_migrator, UID/GID 10001:10001)
# -----------------------------------------------------------------------------

resource "google_cloud_run_v2_job" "db_migrate" {
  name     = "${var.service_name}-migrate"
  location = var.region

  template {
    template {
      service_account = google_service_account.db_migrator.email
      max_retries     = 0
      timeout         = "600s"

      volumes {
        name = "cloudsql"
        cloud_sql_instance {
          instances = [google_sql_database_instance.postgres17.connection_name]
        }
      }

      containers {
        image   = var.container_image
        command = ["python", "-m", "scripts.db_migrate"]

        env {
          name  = "AGENT_ENV"
          value = local.agent_env
        }

        env {
          name  = "APP_DATABASE_ROLE"
          value = var.app_db_user
        }

        env {
          name = "MIGRATION_DATABASE_URL"
          value_source {
            secret_key_ref {
              secret  = data.google_secret_manager_secret.migration_database_url.secret_id
              version = "latest"
            }
          }
        }

        env {
          name = "APP_DATABASE_PASSWORD"
          value_source {
            secret_key_ref {
              secret  = data.google_secret_manager_secret.app_database_password.secret_id
              version = "latest"
            }
          }
        }

        volume_mounts {
          name       = "cloudsql"
          mount_path = "/cloudsql"
        }
      }
    }
  }

  depends_on = [
    google_sql_database.agent_os,
    google_sql_user.agent_os_migrator,
    google_sql_user.agent_os_app,
    google_secret_manager_secret_iam_member.migrator_database_url,
    google_secret_manager_secret_iam_member.migrator_app_db_password,
    google_project_iam_member.migrator_cloudsql_client,
  ]
}

# -----------------------------------------------------------------------------
# Cloud Run v2 API Service (restricted agent_os_app, UID/GID 10001:10001)
# -----------------------------------------------------------------------------

resource "google_cloud_run_v2_service" "api" {
  name     = var.service_name
  location = var.region
  ingress  = "INGRESS_TRAFFIC_ALL"

  template {
    service_account = google_service_account.api_runtime.email

    annotations = {
      "agent-os.dev/container-user" = local.container_user
      "agent-os.dev/hosted-holds"   = "fail_closed_by_default"
    }

    scaling {
      min_instance_count = var.min_instance_count
      max_instance_count = var.max_instance_count
    }

    volumes {
      name = "cloudsql"
      cloud_sql_instance {
        instances = [google_sql_database_instance.postgres17.connection_name]
      }
    }

    containers {
      image   = var.container_image
      command = ["python", "scripts/run_api.py"]

      ports {
        container_port = var.container_port
      }

      env {
        name  = "AGENT_ENV"
        value = local.agent_env
      }

      env {
        name  = "AGENT_API_PORT"
        value = tostring(var.container_port)
      }

      env {
        name  = "VAULTOPS_STUDY_REVIEWERS"
        value = "{}"
      }

      env {
        name  = "VAULTOPS_RELEASE_OPERATORS"
        value = "{}"
      }

      env {
        name  = "AGENT_PURPOSE_GRANTORS"
        value = "{}"
      }

      env {
        name  = "PILOT_SLO_THRESHOLDS"
        value = "{}"
      }

      env {
        name  = "PILOT_SLO_ALERT_WEBHOOKS"
        value = "{}"
      }

      env {
        name = "DATABASE_URL"
        value_source {
          secret_key_ref {
            secret  = data.google_secret_manager_secret.database_url.secret_id
            version = "latest"
          }
        }
      }

      env {
        name = "AGENT_TENANT_KEYS"
        value_source {
          secret_key_ref {
            secret  = data.google_secret_manager_secret.agent_tenant_keys.secret_id
            version = "latest"
          }
        }
      }

      env {
        name = "CITEDESK_ARTIFACT_KEY"
        value_source {
          secret_key_ref {
            secret  = data.google_secret_manager_secret.citedesk_artifact_key.secret_id
            version = "latest"
          }
        }
      }

      dynamic "env" {
        for_each = var.enable_stripe_restricted_key ? [1] : []
        content {
          name = "VAULTOPS_STRIPE_RESTRICTED_KEY"
          value_source {
            secret_key_ref {
              secret  = data.google_secret_manager_secret.vaultops_stripe_restricted_key[0].secret_id
              version = "latest"
            }
          }
        }
      }

      startup_probe {
        http_get {
          path = "/readyz"
          port = var.container_port
        }
        initial_delay_seconds = 5
        period_seconds        = 10
        failure_threshold     = 6
      }

      liveness_probe {
        http_get {
          path = "/healthz"
          port = var.container_port
        }
        period_seconds    = 30
        failure_threshold = 3
      }

      volume_mounts {
        name       = "cloudsql"
        mount_path = "/cloudsql"
      }
    }
  }

  depends_on = [
    google_sql_database.agent_os,
    google_sql_user.agent_os_app,
    google_secret_manager_secret_iam_member.api_database_url,
    google_secret_manager_secret_iam_member.api_tenant_keys,
    google_secret_manager_secret_iam_member.api_citedesk_artifact_key,
    google_project_iam_member.api_cloudsql_client,
  ]
}
