# --- La pantalla: la única puerta para personas. IAP decide quién entra; el agente sigue privado ---
locals {
  telas     = { for regiao, s in var.servicos : regiao => s if s.tela != "" } # las regiones que tienen pantalla
  com_tela  = length(local.telas) > 0 ? 1 : 0
  nome_tela = "passageiro-tela"
}

resource "google_project_service" "iap" {
  count              = local.com_tela
  service            = "iap.googleapis.com"
  disable_on_destroy = false
}

resource "google_service_account" "tela" {
  count        = local.com_tela
  account_id   = local.nome_tela
  display_name = "Muestra la pantalla y llama al agente"
  depends_on   = [google_project_service.apis]
}

resource "google_cloud_run_v2_service" "tela" {
  for_each            = local.telas
  name                = local.nome_tela
  location            = each.key
  deletion_protection = false
  iap_enabled         = true
  template {
    service_account                  = google_service_account.tela[0].email
    timeout                          = "3600s" # Streamlit deja una conexión abierta
    max_instance_request_concurrency = 20
    scaling {
      min_instance_count = 0
      max_instance_count = 1 # el límite de preguntas se cuenta en memoria: exige una sola instancia
    }
    containers {
      image = each.value.tela
      ports {
        container_port = 8080
      }
      resources {
        limits = {
          cpu    = "1"
          memory = "1Gi"
        }
      }
      dynamic "env" {
        for_each = {
          AGENTE_URL    = google_cloud_run_v2_service.agente[each.key].uri
          IAP_AUDIENCIA = "/projects/${data.google_project.atual.number}/locations/${each.key}/services/${local.nome_tela}"
          LIMITE_DIA    = tostring(var.perguntas_por_dia)
          PAUSA_MIN     = "15"
        }
        content {
          name  = env.key
          value = env.value
        }
      }
    }
  }
  depends_on = [google_project_service.iap, google_billing_budget.aviso]
}

# La pantalla puede llamar a este agente y a nada más.
resource "google_cloud_run_v2_service_iam_member" "tela_chama_agente" {
  for_each = local.telas
  name     = google_cloud_run_v2_service.agente[each.key].name
  location = each.key
  role     = "roles/run.invoker"
  member   = google_service_account.tela[0].member
}

# IAP llama a la pantalla en nombre de la persona que ya comprobó.
resource "google_project_service_identity" "iap" {
  provider   = google-beta
  count      = local.com_tela
  service    = "iap.googleapis.com"
  depends_on = [google_project_service.iap]
}

resource "google_cloud_run_v2_service_iam_member" "iap_abre_tela" {
  for_each = local.telas
  name     = google_cloud_run_v2_service.tela[each.key].name
  location = each.key
  role     = "roles/run.invoker"
  member   = google_project_service_identity.iap[0].member
}

resource "google_iap_web_cloud_run_service_iam_binding" "pessoas" {
  for_each               = local.telas
  location               = each.key
  cloud_run_service_name = google_cloud_run_v2_service.tela[each.key].name
  role                   = "roles/iap.httpsResourceAccessor"
  members                = [for e in var.pessoas : "user:${e}"]
}
