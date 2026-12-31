# El agente y la pantalla pasaron de ser uno solo a uno por región. Esto le dice a Terraform que son los mismos.
moved {
  from = google_cloud_run_v2_service.agente[0]
  to   = google_cloud_run_v2_service.agente["southamerica-east1"]
}

moved {
  from = google_cloud_run_v2_service.tela[0]
  to   = google_cloud_run_v2_service.tela["southamerica-east1"]
}

moved {
  from = google_cloud_run_v2_service_iam_member.tela_chama_agente[0]
  to   = google_cloud_run_v2_service_iam_member.tela_chama_agente["southamerica-east1"]
}

moved {
  from = google_cloud_run_v2_service_iam_member.iap_abre_tela[0]
  to   = google_cloud_run_v2_service_iam_member.iap_abre_tela["southamerica-east1"]
}

moved {
  from = google_iap_web_cloud_run_service_iam_binding.pessoas[0]
  to   = google_iap_web_cloud_run_service_iam_binding.pessoas["southamerica-east1"]
}
