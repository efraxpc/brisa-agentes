# Corre sin cuenta de GCP: usa un proveedor simulado.
mock_provider "google" {}

variables {
  projeto           = "projeto-ficticio"
  conta_faturamento = "000000-000000-000000"
  repositorio_id    = "123"
}

run "solo_entra_este_repositorio" {
  command = plan
  assert {
    condition     = google_iam_workload_identity_pool_provider.github.attribute_condition == "assertion.repository_id == '123'"
    error_message = "Google solo debe creerle a este repositorio"
  }
}

run "la_cuenta_del_plan_no_cambia_nada" {
  command = plan
  assert {
    condition     = toset(keys(google_project_iam_member.plan)) == toset(["roles/viewer", "roles/iam.securityReviewer", "roles/serviceusage.serviceUsageConsumer"])
    error_message = "La cuenta del plan solo lee"
  }
  assert {
    condition     = google_storage_bucket_iam_member.plan_estado.role == "roles/storage.objectViewer"
    error_message = "La cuenta del plan no puede cambiar el estado"
  }
  assert {
    condition     = google_storage_bucket_iam_member.plan_guardar.role == "roles/storage.objectCreator" && strcontains(google_storage_bucket_iam_member.plan_guardar.condition[0].expression, "/objects/planes/")
    error_message = "Solo puede agregar archivos en planes/"
  }
}

run "nadie_es_dueno" {
  command = plan
  assert {
    condition     = length(setintersection(keys(google_project_iam_member.aplicar), ["roles/owner", "roles/editor", "roles/resourcemanager.projectIamAdmin"])) == 0
    error_message = "GitHub no debe ser dueño del proyecto"
  }
  assert {
    condition     = strcontains(google_project_iam_member.aplicar_permisos.condition[0].expression, "hasOnly") && !strcontains(google_project_iam_member.aplicar_permisos.condition[0].expression, "roles/owner")
    error_message = "Solo puede dar los permisos de la lista"
  }
}

run "solo_produccion_desde_main_aplica" {
  command = plan
  assert {
    condition     = strcontains(google_iam_workload_identity_pool_provider.github.attribute_mapping["attribute.llave"], "assertion.environment == 'produccion' && assertion.ref == 'refs/heads/main'")
    error_message = "La llave que cambia la nube exige el ambiente produccion y la rama main"
  }
}

run "el_estado_es_privado_y_tiene_versiones" {
  command = plan
  assert {
    condition     = google_storage_bucket.estado.public_access_prevention == "enforced" && google_storage_bucket.estado.versioning[0].enabled
    error_message = "El estado guarda datos privados y debe poder recuperarse"
  }
}
