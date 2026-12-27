# Corre sin cuenta de GCP: `terraform test` usa un proveedor simulado.
mock_provider "google" {}

variables {
  projeto           = "projeto-ficticio"
  conta_faturamento = "000000-000000-000000"
  claude = {
    regra_build  = "fdrl_build"
    regra_agente = "fdrl_agente"
    organizacao  = "org"
    conta        = "svac"
    espaco       = "wrkspc"
  }
}

run "sin_imagen_no_hay_servicio" {
  command = plan
  variables {
    imagem = "" # sin esto usaría la imagen real de terraform.tfvars
  }
  assert {
    condition     = length(google_cloud_run_v2_service.agente) == 0
    error_message = "Cloud Run no debe existir antes de que la pirámide publique una imagen"
  }
}

run "con_imagen_es_barato" {
  command = plan
  variables {
    imagem = "exemplo/agente:1"
  }
  assert {
    condition     = google_cloud_run_v2_service.agente[0].template[0].scaling[0].min_instance_count == 0
    error_message = "Debe apagarse cuando nadie lo usa"
  }
  assert {
    condition     = google_cloud_run_v2_service.agente[0].template[0].scaling[0].max_instance_count == 1
    error_message = "Máximo una instancia"
  }
}

run "claude_por_api_sin_vertex" {
  command = plan
  variables {
    imagem = "exemplo/agente:1"
  }
  assert {
    condition     = !contains(keys(google_project_service.apis), "aiplatform.googleapis.com") && length(google_project_iam_member.agente) == 0
    error_message = "Con la API de Anthropic no hace falta Vertex"
  }
  assert {
    condition     = one([for e in google_cloud_run_v2_service.agente[0].template[0].containers[0].env : e.value if e.name == "ANTHROPIC_FEDERATION_RULE_ID"]) == "fdrl_agente"
    error_message = "Cloud Run debe usar su propia regla, no la de Cloud Build"
  }
}

run "claude_en_gcp_no_usa_la_regla" {
  command = plan
  variables {
    imagem  = "exemplo/agente:1"
    cerebro = "gcp"
  }
  assert {
    condition     = contains(keys(google_project_service.apis), "aiplatform.googleapis.com") && !contains([for e in google_cloud_run_v2_service.agente[0].template[0].containers[0].env : e.name], "ANTHROPIC_FEDERATION_RULE_ID")
    error_message = "En modo gcp se usa Vertex y no la regla"
  }
}

run "el_aviso_cuenta_el_gasto_antes_del_credito" {
  command = plan
  assert {
    condition     = google_billing_budget.aviso.budget_filter[0].credit_types_treatment == "EXCLUDE_ALL_CREDITS"
    error_message = "El crédito de bienvenida escondería el gasto"
  }
}

run "bucket_privado" {
  command = plan
  assert {
    condition     = google_storage_bucket.fontes.public_access_prevention == "enforced"
    error_message = "El bucket no puede ser público"
  }
}
