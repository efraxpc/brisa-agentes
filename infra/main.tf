data "google_project" "atual" {
  project_id = var.projeto
}

resource "google_project_service" "apis" {
  for_each = toset(concat([
    "iam.googleapis.com",                                                                                                                       # cuentas de servicio
    "iamcredentials.googleapis.com",                                                                                                            # Cloud Build demuestra a Claude quién es
    "firestore.googleapis.com",                                                                                                                 # memoria de largo plazo
    "run.googleapis.com",                                                                                                                       # ejecuta el agente
    "cloudbuild.googleapis.com",                                                                                                                # corre la pirámide antes de publicar
    "artifactregistry.googleapis.com",                                                                                                          # guarda la imagen
    "bigquery.googleapis.com",                                                                                                                  # histórico de notas
    "billingbudgets.googleapis.com",                                                                                                            # alerta de gasto
  ], var.rastrear ? ["telemetry.googleapis.com", "cloudtrace.googleapis.com"] : [], var.cerebro == "gcp" ? ["aiplatform.googleapis.com"] : [])) # Claude en Model Garden: se cobra aparte
  service            = each.value
  disable_on_destroy = false
}

# --- Aviso de gasto: se crea antes que todo lo que puede cobrar ---
resource "google_billing_budget" "aviso" {
  billing_account = var.conta_faturamento
  display_name    = "passageiro-evals"
  budget_filter {
    projects = ["projects/${data.google_project.atual.number}"]
    # Sin esto, el crédito de bienvenida taparía el gasto y el aviso no llegaría.
    credit_types_treatment = "EXCLUDE_ALL_CREDITS"
  }
  amount {
    specified_amount {
      units = tostring(var.orcamento_mensal)
    }
  }
  dynamic "threshold_rules" {
    for_each = [0.25, 0.5, 0.9, 1.0]
    content {
      threshold_percent = threshold_rules.value
    }
  }
  depends_on = [google_project_service.apis]
}

# --- Identidades: una por función, cada una con lo mínimo ---
resource "google_service_account" "agente" {
  account_id   = "passageiro-agente"
  display_name = "Ejecuta el agente"
  depends_on   = [google_project_service.apis]
}

resource "google_service_account" "build" {
  account_id   = "passageiro-build"
  display_name = "Corre la pirámide y publica la imagen"
  depends_on   = [google_project_service.apis]
}

resource "google_project_iam_member" "agente" {
  count   = var.cerebro == "gcp" ? 1 : 0
  project = var.projeto
  role    = "roles/aiplatform.user"
  member  = google_service_account.agente.member
}

resource "google_project_iam_member" "build" {
  for_each = toset(concat(["roles/logging.logWriter", "roles/bigquery.jobUser"], var.cerebro == "gcp" ? ["roles/aiplatform.user"] : []))
  project  = var.projeto
  role     = each.value
  member   = google_service_account.build.member
}

# --- Memoria de largo plazo: recuerdos y fecha de vigencia de cada regla ---
resource "google_firestore_database" "memoria" {
  name            = "(default)"
  location_id     = var.regiao
  type            = "FIRESTORE_NATIVE"
  deletion_policy = "DELETE"
  depends_on      = [google_project_service.apis, google_billing_budget.aviso]
}

# Cloud Build no entrega su identidad por el servidor de metadatos: la pide a esta API, y solo la suya.
resource "google_service_account_iam_member" "build_identidad" {
  service_account_id = google_service_account.build.name
  role               = "roles/iam.serviceAccountOpenIdTokenCreator"
  member             = google_service_account.build.member
}

# --- Imagen del agente ---
resource "google_artifact_registry_repository" "imagens" {
  repository_id = "passageiro"
  location      = var.regiao
  format        = "DOCKER"
  cleanup_policies {
    id     = "guardar-5"
    action = "KEEP"
    most_recent_versions {
      keep_count = 5
    }
  }
  cleanup_policies {
    id     = "borrar-viejas"
    action = "DELETE"
    condition {
      older_than = "2592000s"
    }
  }
  depends_on = [google_project_service.apis, google_billing_budget.aviso]
}

resource "google_artifact_registry_repository_iam_member" "build" {
  repository = google_artifact_registry_repository.imagens.name
  location   = var.regiao
  role       = "roles/artifactregistry.writer"
  member     = google_service_account.build.member
}

# --- Código que Cloud Build recibe ---
resource "google_storage_bucket" "fontes" {
  name                        = "${var.projeto}-passageiro-fontes"
  location                    = var.regiao
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  force_destroy               = true
  lifecycle_rule {
    condition {
      age = 7
    }
    action {
      type = "Delete"
    }
  }
  depends_on = [google_project_service.apis]
}

resource "google_storage_bucket_iam_member" "build" {
  bucket = google_storage_bucket.fontes.name
  role   = "roles/storage.objectViewer"
  member = google_service_account.build.member
}

# --- Histórico de notas: permite ver si el agente empeora con el tiempo ---
resource "google_bigquery_dataset" "avaliacoes" {
  dataset_id                 = "passageiro"
  location                   = var.regiao
  delete_contents_on_destroy = true
  depends_on                 = [google_project_service.apis]
}

resource "google_bigquery_table" "notas" {
  dataset_id          = google_bigquery_dataset.avaliacoes.dataset_id
  table_id            = "notas"
  deletion_protection = false
  time_partitioning {
    type  = "DAY"
    field = "momento"
  }
  schema = jsonencode([
    { name = "momento", type = "TIMESTAMP", mode = "REQUIRED" },
    { name = "commit", type = "STRING", mode = "REQUIRED" },
    { name = "pergunta_id", type = "STRING", mode = "REQUIRED" },
    { name = "nota", type = "INTEGER", mode = "REQUIRED" },
    { name = "falhas_codigo", type = "INTEGER", mode = "REQUIRED" },
    { name = "juiz", type = "STRING", mode = "REQUIRED" },
    { name = "rubrica", type = "STRING", mode = "REQUIRED" },
  ])
}

resource "google_bigquery_dataset_iam_member" "build" {
  dataset_id = google_bigquery_dataset.avaliacoes.dataset_id
  role       = "roles/bigquery.dataEditor"
  member     = google_service_account.build.member
}

# --- El agente. Privado, y sin costo de cómputo cuando nadie lo usa ---
resource "google_cloud_run_v2_service" "agente" {
  count               = var.imagem == "" ? 0 : 1
  name                = "passageiro-agente"
  location            = var.regiao
  deletion_protection = false
  template {
    service_account                  = google_service_account.agente.email
    timeout                          = "300s"
    max_instance_request_concurrency = 4
    scaling {
      min_instance_count = 0
      max_instance_count = 1
    }
    containers {
      image = var.imagem
      # Con trazas se agrega --otel_to_cloud. Sin trazas manda el comando de la imagen.
      command = var.rastrear ? ["adk"] : null
      args    = var.rastrear ? ["api_server", "--host", "0.0.0.0", "--port", "8080", "--no_use_local_storage", "--otel_to_cloud", "/app/agentes"] : null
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
          CEREBRO               = var.cerebro
          GOOGLE_CLOUD_PROJECT  = var.projeto
          GOOGLE_CLOUD_LOCATION = "global"
        }
        content {
          name  = env.key
          value = env.value
        }
      }
      dynamic "env" {
        for_each = var.rastrear ? {
          OTEL_SERVICE_NAME                                  = "passageiro-agente"
          OTEL_RESOURCE_ATTRIBUTES                           = "service.instance.id=unica,cloud.region=${var.regiao}" # Google rechaza las métricas sin esto; hay como máximo una instancia
          ADK_CAPTURE_MESSAGE_CONTENT_IN_SPANS               = "false"                                                # el formato antiguo de ADK guarda el texto
          OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT = "NO_CONTENT"
          OTEL_TRACES_SAMPLER                                = "always_on" # Cloud Run marca casi todos los pedidos como "no rastrear"
          OTEL_BSP_SCHEDULE_DELAY                            = "500"       # entre pedidos Cloud Run quita la CPU: conviene enviar pronto
        } : {}
        content {
          name  = env.key
          value = env.value
        }
      }
      # Identificadores, no claves: solo sirven junto con la identidad de esta cuenta de servicio.
      dynamic "env" {
        for_each = var.cerebro == "api" ? {
          ANTHROPIC_FEDERATION_RULE_ID = var.claude.regra_agente
          ANTHROPIC_ORGANIZATION_ID    = var.claude.organizacao
          ANTHROPIC_SERVICE_ACCOUNT_ID = var.claude.conta
          ANTHROPIC_WORKSPACE_ID       = var.claude.espaco
        } : {}
        content {
          name  = env.key
          value = env.value
        }
      }
    }
  }
  depends_on = [google_project_iam_member.agente, google_project_iam_member.rastros, google_billing_budget.aviso]
}

# Solo escribir trazas, métricas y registros. No puede leerlos.
resource "google_project_iam_member" "rastros" {
  for_each = toset(var.rastrear ? ["roles/telemetry.writer", "roles/serviceusage.serviceUsageConsumer"] : [])
  project  = var.projeto
  role     = each.value
  member   = google_service_account.agente.member
}
