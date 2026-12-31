# La conexión entre GitHub Actions y Google Cloud. Va aparte de infra/ para que
# el workflow no pueda cambiar sus propios permisos. La aplica Efrain desde su PC.

resource "google_project_service" "apis" {
  for_each = toset([
    "cloudresourcemanager.googleapis.com", # leer el proyecto y sus permisos
    "iam.googleapis.com",
    "iamcredentials.googleapis.com", # entregar el permiso temporal
    "sts.googleapis.com",            # cambiar la identidad de GitHub por una de Google
  ])
  service            = each.value
  disable_on_destroy = false
}

# --- El estado de Terraform: privado y con versiones, por si uno se daña ---
resource "google_storage_bucket" "estado" {
  name                        = "${var.projeto}-terraform-estado"
  location                    = var.regiao_estado
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  versioning {
    enabled = true
  }
  lifecycle_rule {
    condition {
      num_newer_versions = 20
      with_state         = "ARCHIVED"
    }
    action {
      type = "Delete"
    }
  }
  lifecycle_rule {
    condition {
      age            = 30
      matches_prefix = ["planes/"]
    }
    action {
      type = "Delete"
    }
  }
  lifecycle {
    prevent_destroy = true
  }
}

# --- A quién le cree Google: solo a este repositorio ---
resource "google_iam_workload_identity_pool" "github" {
  workload_identity_pool_id = "github"
  display_name              = "GitHub Actions"
  depends_on                = [google_project_service.apis]
}

resource "google_iam_workload_identity_pool_provider" "github" {
  workload_identity_pool_id          = google_iam_workload_identity_pool.github.workload_identity_pool_id
  workload_identity_pool_provider_id = "brisa-agentes"
  display_name                       = "brisa-agentes"
  # Se compara el número y no el nombre: el nombre lo podría usar otra persona si el repositorio se borra.
  attribute_condition = "assertion.repository_id == '${var.repositorio_id}'"
  attribute_mapping = {
    "google.subject"          = "assertion.sub"
    "attribute.repository_id" = "assertion.repository_id"
    # Solo el ambiente "produccion", desde main, recibe la llave que cambia la nube.
    "attribute.llave" = "has(assertion.environment) && assertion.environment == 'produccion' && assertion.ref == 'refs/heads/main' ? 'aplicar' : 'leer'"
  }
  oidc {
    issuer_uri = "https://token.actions.githubusercontent.com"
  }
}

# --- Dos identidades: una mira, otra cambia ---
resource "google_service_account" "plan" {
  account_id   = "github-plan"
  display_name = "GitHub Actions: calcula el plan, no cambia nada"
  depends_on   = [google_project_service.apis]
}

resource "google_service_account" "aplicar" {
  account_id   = "github-aplicar"
  display_name = "GitHub Actions: aplica el plan aprobado"
  depends_on   = [google_project_service.apis]
}

resource "google_service_account_iam_member" "plan" {
  service_account_id = google_service_account.plan.name
  role               = "roles/iam.workloadIdentityUser"
  member             = "principalSet://iam.googleapis.com/${google_iam_workload_identity_pool.github.name}/attribute.repository_id/${var.repositorio_id}"
}

resource "google_service_account_iam_member" "aplicar" {
  service_account_id = google_service_account.aplicar.name
  role               = "roles/iam.workloadIdentityUser"
  member             = "principalSet://iam.googleapis.com/${google_iam_workload_identity_pool.github.name}/attribute.llave/aplicar"
}

locals {
  leer = [
    "roles/viewer",
    "roles/iam.securityReviewer",              # ver quién tiene cada permiso
    "roles/serviceusage.serviceUsageConsumer", # usar las API del proyecto
  ]
  cambiar = [
    "roles/artifactregistry.admin",
    "roles/bigquery.admin",
    "roles/datastore.owner",
    "roles/iam.serviceAccountAdmin",
    "roles/iam.serviceAccountUser",
    "roles/iap.admin",
    "roles/run.admin",
    "roles/serviceusage.serviceUsageAdmin",
    "roles/storage.admin",
  ]
  # Los únicos permisos de proyecto que el workflow puede dar o quitar. Son los que usa infra/.
  puede_dar = [
    "roles/aiplatform.user",
    "roles/bigquery.jobUser",
    "roles/logging.logWriter",
    "roles/serviceusage.serviceUsageConsumer",
    "roles/telemetry.writer",
  ]
}

resource "google_project_iam_member" "plan" {
  for_each = toset(local.leer)
  project  = var.projeto
  role     = each.value
  member   = google_service_account.plan.member
}

resource "google_project_iam_member" "aplicar" {
  for_each = toset(concat(local.leer, local.cambiar))
  project  = var.projeto
  role     = each.value
  member   = google_service_account.aplicar.member
}

resource "google_project_iam_member" "aplicar_permisos" {
  project = var.projeto
  role    = "roles/resourcemanager.projectIamAdmin"
  member  = google_service_account.aplicar.member
  condition {
    title       = "solo_permisos_del_agente"
    description = "No puede nombrarse dueño del proyecto"
    expression  = "api.getAttribute('iam.googleapis.com/modifiedGrantsByRole', []).hasOnly([${join(", ", [for r in local.puede_dar : "'${r}'"])}])"
  }
}

# Leer el estado, sin poder cambiarlo.
resource "google_storage_bucket_iam_member" "plan_estado" {
  bucket = google_storage_bucket.estado.name
  role   = "roles/storage.objectViewer"
  member = google_service_account.plan.member
}

# El plan completo se guarda aquí y no en GitHub, porque trae correos e identificadores.
# Puede agregar archivos en planes/, pero no reemplazar ni tocar el estado.
resource "google_storage_bucket_iam_member" "plan_guardar" {
  bucket = google_storage_bucket.estado.name
  role   = "roles/storage.objectCreator"
  member = google_service_account.plan.member
  condition {
    title      = "solo_planes"
    expression = "resource.name.startsWith('projects/_/buckets/${google_storage_bucket.estado.name}/objects/planes/')"
  }
}

# El aviso de gasto vive en la cuenta de facturación, fuera del proyecto.
resource "google_billing_account_iam_member" "plan" {
  billing_account_id = var.conta_faturamento
  role               = "roles/billing.viewer"
  member             = google_service_account.plan.member
}

resource "google_billing_account_iam_member" "aplicar" {
  billing_account_id = var.conta_faturamento
  role               = "roles/billing.costsManager"
  member             = google_service_account.aplicar.member
}
