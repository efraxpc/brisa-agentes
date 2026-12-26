output "repositorio" {
  value = "${var.regiao}-docker.pkg.dev/${var.projeto}/${google_artifact_registry_repository.imagens.repository_id}"
}

output "conta_build" {
  value = google_service_account.build.id
}

output "bucket_fontes" {
  value = google_storage_bucket.fontes.name
}

output "url_agente" {
  value = one(google_cloud_run_v2_service.agente[*].uri)
}
