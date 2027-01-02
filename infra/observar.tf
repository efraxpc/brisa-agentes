# --- Observar (spec 005): las señales salen del registro que el agente escribe al terminar cada pedido ---
locals {
  observar = var.observar ? 1 : 0
  avisar   = var.observar && var.correo_avisos != "" ? 1 : 0
  registro = "resource.type=\"cloud_run_revision\" AND resource.labels.service_name=\"passageiro-agente\" AND jsonPayload.evento=\"pedido_concluido\""
  pedidos  = "metric.type=\"logging.googleapis.com/user/passageiro_pedidos\" AND resource.type=\"cloud_run_revision\""
  segundos = "metric.type=\"logging.googleapis.com/user/passageiro_segundos\" AND resource.type=\"cloud_run_revision\""
  caidas   = "metric.type=\"run.googleapis.com/request_count\" AND resource.type=\"cloud_run_revision\" AND resource.labels.service_name=\"passageiro-agente\" AND metric.labels.response_code_class=\"5xx\""
  personas = "metric.labels.origem=\"pessoa\"" # nuestras pruebas no cuentan
}

resource "google_project_service" "observar" {
  for_each           = toset(var.observar ? ["logging.googleapis.com", "monitoring.googleapis.com"] : [])
  service            = each.value
  disable_on_destroy = false
}

resource "google_logging_metric" "pedidos" {
  count  = local.observar
  name   = "passageiro_pedidos"
  filter = local.registro
  metric_descriptor {
    metric_kind = "DELTA"
    value_type  = "INT64"
    dynamic "labels" {
      for_each = toset(["status", "tema", "origem"])
      content {
        key        = labels.value
        value_type = "STRING"
      }
    }
  }
  label_extractors = { for campo in ["status", "tema", "origem"] : campo => "EXTRACT(jsonPayload.${campo})" }
  depends_on       = [google_project_service.observar]
}

resource "google_logging_metric" "segundos" {
  count           = local.observar
  name            = "passageiro_segundos"
  filter          = local.registro
  value_extractor = "EXTRACT(jsonPayload.segundos)"
  metric_descriptor {
    metric_kind = "DELTA"
    value_type  = "DISTRIBUTION"
    unit        = "s"
    labels {
      key        = "origem"
      value_type = "STRING"
    }
  }
  label_extractors = { origem = "EXTRACT(jsonPayload.origem)" }
  bucket_options {
    exponential_buckets { # de medio segundo a unos 5 minutos, el máximo de un pedido
      num_finite_buckets = 32
      growth_factor      = 1.22
      scale              = 0.5
    }
  }
  depends_on = [google_project_service.observar]
}

resource "google_monitoring_notification_channel" "correo" {
  count        = local.avisar
  display_name = "Avisos del agente"
  type         = "email"
  labels       = { email_address = var.correo_avisos }
  depends_on   = [google_project_service.observar]
}

# Solo dos avisos. Los porcentajes se miran en la revisión semanal: con poco uso, un caso los mueve mucho.
resource "google_monitoring_alert_policy" "avisos" {
  for_each = local.avisar == 0 ? {} : {
    revision = {
      nombre = "El agente se rindió 3 veces o más en 6 horas"
      filtro = "${local.pedidos} AND ${local.personas} AND metric.labels.status=\"precisa_revisao\""
      ayuda  = "Hubo pedidos que fallaron dos veces. Sigue docs/RUTINA_OBSERVAR.md desde el paso 2."
    }
    caidas = {
      nombre = "El agente se cayó 3 veces o más en 6 horas"
      filtro = local.caidas
      ayuda  = "Cloud Run devolvió errores 5xx. Mira los registros del servicio passageiro-agente y si la API de Claude responde."
    }
  }
  display_name          = each.value.nombre
  combiner              = "OR"
  notification_channels = [google_monitoring_notification_channel.correo[0].name]
  conditions {
    display_name = each.value.nombre
    condition_threshold {
      filter          = each.value.filtro
      comparison      = "COMPARISON_GT"
      threshold_value = 2
      duration        = "0s"
      aggregations {
        alignment_period     = "21600s"
        per_series_aligner   = "ALIGN_SUM"
        cross_series_reducer = "REDUCE_SUM"
      }
    }
  }
  documentation {
    content   = each.value.ayuda
    mime_type = "text/markdown"
  }
  depends_on = [google_logging_metric.pedidos]
}

resource "google_monitoring_dashboard" "agente" {
  count = local.observar
  dashboard_json = jsonencode({
    displayName = "Agente de derechos: uso real"
    gridLayout = {
      columns = "2"
      widgets = [for g in [
        { titulo = "Pedidos de personas por día, según cómo terminaron", filtro = "${local.pedidos} AND ${local.personas}", periodo = "86400s", alinear = "ALIGN_SUM", reducir = "REDUCE_SUM", grupo = ["metric.label.status"], tipo = "STACKED_BAR" },
        { titulo = "Pedidos de personas por día, según el tema", filtro = "${local.pedidos} AND ${local.personas}", periodo = "86400s", alinear = "ALIGN_SUM", reducir = "REDUCE_SUM", grupo = ["metric.label.tema"], tipo = "STACKED_BAR" },
        { titulo = "Segundos por pedido: la mitad tarda menos que esto", filtro = "${local.segundos} AND ${local.personas}", periodo = "3600s", alinear = "ALIGN_DELTA", reducir = "REDUCE_PERCENTILE_50", grupo = [], tipo = "LINE" },
        { titulo = "Caídas por día (errores 5xx, incluye nuestras pruebas)", filtro = local.caidas, periodo = "86400s", alinear = "ALIGN_SUM", reducir = "REDUCE_SUM", grupo = [], tipo = "STACKED_BAR" },
        ] : {
        title = g.titulo
        xyChart = {
          dataSets = [{
            plotType = g.tipo
            timeSeriesQuery = {
              timeSeriesFilter = {
                filter = g.filtro
                aggregation = {
                  alignmentPeriod    = g.periodo
                  perSeriesAligner   = g.alinear
                  crossSeriesReducer = g.reducir
                  groupByFields      = g.grupo
                }
              }
            }
          }]
        }
      }]
    }
  })
  depends_on = [google_logging_metric.pedidos, google_logging_metric.segundos]
}
