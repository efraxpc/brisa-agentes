output "proveedor" {
  value = google_iam_workload_identity_pool_provider.github.name
}

output "cuenta_plan" {
  value = google_service_account.plan.email
}

output "cuenta_aplicar" {
  value = google_service_account.aplicar.email
}

output "bucket_estado" {
  value = google_storage_bucket.estado.name
}
