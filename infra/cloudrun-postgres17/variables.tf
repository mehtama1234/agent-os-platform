variable "project_id" {
  description = "GCP project ID hosting the Agent OS staging or production deployment."
  type        = string

  validation {
    condition     = length(trimspace(var.project_id)) > 0
    error_message = "project_id must be a non-empty GCP project ID."
  }
}

variable "region" {
  description = "GCP region for Cloud Run v2 and Cloud SQL PostgreSQL 17."
  type        = string
  default     = "us-central1"
}

variable "environment" {
  description = "Runtime AGENT_ENV value. Must be 'staging' or 'production' so fail-closed hosted holds remain active."
  type        = string
  default     = "staging"

  validation {
    condition     = contains(["staging", "production"], var.environment)
    error_message = "environment must be 'staging' or 'production' (never 'development' or 'test')."
  }
}

variable "service_name" {
  description = "Cloud Run v2 service name for the Agent OS API and console."
  type        = string
  default     = "agent-os-pilot"
}

variable "container_image" {
  description = "Immutable container image URI (prefer digest-pinned) built from the repository Dockerfile (UID/GID 10001:10001)."
  type        = string

  validation {
    condition     = length(trimspace(var.container_image)) > 0
    error_message = "container_image must be set to a built Agent OS image URI."
  }
}

variable "container_port" {
  description = "HTTP port exposed by the Agent OS API container (AGENT_API_PORT)."
  type        = number
  default     = 8787
}

variable "db_instance_name" {
  description = "Cloud SQL PostgreSQL 17 instance name."
  type        = string
  default     = "agent-os-pilot-pg17"
}

variable "db_name" {
  description = "PostgreSQL database name."
  type        = string
  default     = "agent_os"
}

variable "db_tier" {
  description = "Cloud SQL machine tier."
  type        = string
  default     = "db-custom-2-4096"
}

variable "migrator_db_user" {
  description = "Schema-owning migration role used exclusively by the one-shot Alembic migration job."
  type        = string
  default     = "agent_os_migrator"

  validation {
    condition     = var.migrator_db_user != "agent_os_app" && length(trimspace(var.migrator_db_user)) > 0
    error_message = "migrator_db_user must be distinct from the restricted runtime role agent_os_app."
  }
}

variable "app_db_user" {
  description = "Restricted runtime database role (NOSUPERUSER, NOBYPASSRLS, NOINHERIT) used exclusively by the API service."
  type        = string
  default     = "agent_os_app"

  validation {
    condition     = var.app_db_user != "agent_os_migrator" && length(trimspace(var.app_db_user)) > 0
    error_message = "app_db_user must be distinct from the schema-owning migrator role."
  }
}

variable "enable_stripe_restricted_key" {
  description = "Whether to mount the optional VAULTOPS_STRIPE_RESTRICTED_KEY secret into the Cloud Run API service."
  type        = bool
  default     = false
}

variable "secret_id_database_url" {
  description = "Secret Manager secret ID holding the restricted runtime DATABASE_URL (agent_os_app)."
  type        = string
  default     = "agent-os-database-url"
}

variable "secret_id_migration_database_url" {
  description = "Secret Manager secret ID holding MIGRATION_DATABASE_URL (agent_os_migrator) for the one-shot migration job."
  type        = string
  default     = "agent-os-migration-database-url"
}

variable "secret_id_app_database_password" {
  description = "Secret Manager secret ID holding APP_DATABASE_PASSWORD for provisioning the restricted agent_os_app role."
  type        = string
  default     = "agent-os-app-database-password"
}

variable "secret_id_migrator_database_password" {
  description = "Secret Manager secret ID holding the password for the Cloud SQL agent_os_migrator user."
  type        = string
  default     = "agent-os-migrator-database-password"
}

variable "secret_id_agent_tenant_keys" {
  description = "Secret Manager secret ID holding the AGENT_TENANT_KEYS JSON map."
  type        = string
  default     = "agent-os-tenant-keys"
}

variable "secret_id_citedesk_artifact_key" {
  description = "Secret Manager secret ID holding the 32-byte URL-safe base64 CITEDESK_ARTIFACT_KEY."
  type        = string
  default     = "agent-os-citedesk-artifact-key"
}

variable "secret_id_vaultops_stripe_restricted_key" {
  description = "Secret Manager secret ID holding the optional VAULTOPS_STRIPE_RESTRICTED_KEY."
  type        = string
  default     = "agent-os-vaultops-stripe-restricted-key"
}

variable "min_instance_count" {
  description = "Minimum Cloud Run v2 API instances."
  type        = number
  default     = 0
}

variable "max_instance_count" {
  description = "Maximum Cloud Run v2 API instances."
  type        = number
  default     = 4
}
