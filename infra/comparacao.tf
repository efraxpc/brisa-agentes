# El mismo agente en Agent Runtime, solo para comparar. Se borra con comparar = false.
# Misma imagen, cuenta de servicio, CPU, memoria y límites que Cloud Run: así la diferencia viene del lugar.
# Quien arranca el contenedor es un agente de servicio de Google: solo puede leer este repositorio.
resource "google_artifact_registry_repository_iam_member" "agent_runtime" {
  count      = var.comparar ? 1 : 0
  repository = google_artifact_registry_repository.imagens.name
  location   = var.regiao
  role       = "roles/artifactregistry.reader"
  member     = "serviceAccount:service-${data.google_project.atual.number}@gcp-sa-aiplatform-re.iam.gserviceaccount.com"
  depends_on = [google_project_service.apis]
}

resource "google_vertex_ai_reasoning_engine" "agente" {
  count           = var.comparar && var.imagem != "" ? 1 : 0
  display_name    = "passageiro-agente"
  description     = "Comparación con Cloud Run: mismo contenedor"
  region          = var.regiao
  deletion_policy = "FORCE"
  spec {
    agent_framework = "google-adk"
    service_account = google_service_account.agente.email
    container_spec {
      image_uri = var.imagem
      port      = 8080
    }
    deployment_spec {
      min_instances         = 0
      max_instances         = 1
      container_concurrency = 4
      resource_limits = {
        cpu    = "1"
        memory = "1Gi"
      }
      # GOOGLE_CLOUD_PROJECT y GOOGLE_CLOUD_LOCATION los pone el propio servicio.
      dynamic "env" {
        for_each = {
          CEREBRO                      = var.cerebro
          ANTHROPIC_FEDERATION_RULE_ID = var.claude.regra_agente
          ANTHROPIC_ORGANIZATION_ID    = var.claude.organizacao
          ANTHROPIC_SERVICE_ACCOUNT_ID = var.claude.conta
          ANTHROPIC_WORKSPACE_ID       = var.claude.espaco
        }
        content {
          name  = env.key
          value = env.value
        }
      }
    }
  }
  depends_on = [google_artifact_registry_repository_iam_member.agent_runtime, google_billing_budget.aviso]
}
