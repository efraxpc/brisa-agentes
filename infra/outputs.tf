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
  value = { for regiao, s in google_cloud_run_v2_service.agente : regiao => s.uri }
}

output "substituicoes" {
  description = "Para gcloud builds submit --substitutions; falta agregar _COMMIT"
  value = join(",", [
    "_REPOSITORIO=${var.regiao}-docker.pkg.dev/${var.projeto}/${google_artifact_registry_repository.imagens.repository_id}",
    "_CONTA=${google_service_account.build.email}",
    "_REGRA=${var.claude.regra_build}",
    "_ORG=${var.claude.organizacao}",
    "_CLAUDE_CONTA=${var.claude.conta}",
    "_ESPACO=${var.claude.espaco}",
  ])
}

output "url_tela" {
  value = { for regiao, s in google_cloud_run_v2_service.tela : regiao => s.uri }
}
