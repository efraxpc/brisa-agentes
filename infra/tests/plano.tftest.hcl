# Corre sin cuenta de GCP: `terraform test` usa un proveedor simulado.
mock_provider "google" {}
mock_provider "google-beta" {}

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

run "sin_imagen_no_hay_pantalla" {
  command = plan
  variables {
    imagem      = "exemplo/agente:1"
    imagem_tela = ""
  }
  assert {
    condition     = length(google_cloud_run_v2_service.tela) == 0 && length(google_service_account.tela) == 0
    error_message = "La pantalla no debe existir sin imagen"
  }
}

run "pantalla_protegida_y_barata" {
  command = plan
  variables {
    imagem      = "exemplo/agente:1"
    imagem_tela = "exemplo/tela:1"
    pessoas     = ["eu@exemplo.com"]
  }
  assert {
    condition     = google_cloud_run_v2_service.tela[0].iap_enabled
    error_message = "La pantalla siempre va detrás de IAP"
  }
  assert {
    condition     = google_cloud_run_v2_service.tela[0].template[0].scaling[0].min_instance_count == 0 && google_cloud_run_v2_service.tela[0].template[0].scaling[0].max_instance_count == 1
    error_message = "De 0 a 1 instancia"
  }
  assert {
    condition     = google_iap_web_cloud_run_service_iam_binding.pessoas[0].members == toset(["user:eu@exemplo.com"])
    error_message = "Solo entra la lista"
  }
  assert {
    condition     = google_cloud_run_v2_service_iam_member.tela_chama_agente[0].name == "passageiro-agente" && google_cloud_run_v2_service_iam_member.tela_chama_agente[0].role == "roles/run.invoker"
    error_message = "La pantalla solo puede llamar al agente"
  }
}

run "trazas_sin_el_texto_de_la_persona" {
  command = plan
  variables {
    imagem   = "exemplo/agente:1"
    rastrear = true
  }
  assert {
    condition     = contains(google_cloud_run_v2_service.agente[0].template[0].containers[0].args, "--otel_to_cloud")
    error_message = "Falta la opción que envía las trazas"
  }
  assert {
    condition     = one([for e in google_cloud_run_v2_service.agente[0].template[0].containers[0].env : e.value if e.name == "ADK_CAPTURE_MESSAGE_CONTENT_IN_SPANS"]) == "false"
    error_message = "Las trazas no deben guardar preguntas ni respuestas"
  }
}

run "sin_trazas_no_hay_permisos_de_mas" {
  command = plan
  variables {
    imagem   = "exemplo/agente:1"
    rastrear = false
  }
  assert {
    condition     = length(google_project_iam_member.rastros) == 0
    error_message = "Sin trazas no hacen falta permisos"
  }
}
