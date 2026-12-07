output "cloud_run_service_uri" {
  description = "HTTPS endpoint for the deployed Agent OS Cloud Run v2 API service."
  value       = google_cloud_run_v2_service.api.uri
}

output "cloud_run_migration_job_name" {
  description = "Cloud Run v2 one-shot Alembic migration job name (run before serving traffic)."
  value       = google_cloud_run_v2_job.db_migrate.name
}

output "cloud_sql_connection_name" {
  description = "Cloud SQL PostgreSQL 17 instance connection name."
  value       = google_sql_database_instance.postgres17.connection_name
}

output "migrator_db_user" {
  description = "Schema-owning PostgreSQL role used solely by the migration job."
  value       = google_sql_user.agent_os_migrator.name
}

output "app_db_user" {
  description = "Restricted runtime PostgreSQL role (NOSUPERUSER, NOBYPASSRLS, NOINHERIT)."
  value       = google_sql_user.agent_os_app.name
}

output "api_service_account_email" {
  description = "Service account email attached to the Cloud Run API runtime."
  value       = google_service_account.api_runtime.email
}

output "migrator_service_account_email" {
  description = "Service account email attached to the Cloud Run DB migration job."
  value       = google_service_account.db_migrator.email
}

output "m4_qualification_status" {
  description = "Explicit reminder that infrastructure provisioning alone does not clear M4 or M5."
  value       = "not_cleared_requires_signed_owner_evidence_and_distinct_reviewer_signoff"
}
