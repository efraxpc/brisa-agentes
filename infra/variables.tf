variable "projeto" {
  description = "ID de un proyecto PERSONAL de GCP, nunca de un cliente o empleador"
  type        = string
}

variable "regiao" {
  description = "Región de la base: Firestore, BigQuery, bucket y repositorio de imágenes"
  type        = string
  default     = "southamerica-east1"
}

variable "conta_faturamento" {
  description = "ID de la cuenta de facturación (XXXXXX-XXXXXX-XXXXXX)"
  type        = string
}

variable "orcamento_mensal" {
  description = "Presupuesto mensal en la moneda de la cuenta. Solo AVISA, no corta el gasto"
  type        = number
  default     = 25
}

variable "cerebro" {
  description = "api = Claude por la API de Anthropic, sin clave. gcp = Claude en Model Garden, cobrado por Google"
  type        = string
  default     = "api"
  validation {
    condition     = contains(["api", "gcp"], var.cerebro)
    error_message = "Usa api o gcp."
  }
}

variable "claude" {
  description = "Identificadores de la conexión sin clave (Claude Console, Workload identity). No son secretos"
  type = object({
    regra_build  = string
    regra_agente = string
    organizacao  = string
    conta        = string
    espaco       = string
  })
}

variable "servicos" {
  description = "Regiones donde corren el agente y la pantalla, con la imagen de cada uno. Vacía = Cloud Run no se crea. Sin tela = esa región no tiene pantalla"
  type = map(object({
    agente = string
    tela   = optional(string, "")
  }))
  default = {}
}

variable "pessoas" {
  description = "Cuentas de Google que pueden abrir la pantalla"
  type        = list(string)
  default     = []
}

variable "perguntas_por_dia" {
  description = "Límite por persona. Protege los créditos de Claude"
  type        = number
  default     = 30
  validation {
    condition     = var.perguntas_por_dia > 0
    error_message = "Debe haber un límite."
  }
}

variable "rastrear" {
  description = "Envía a Cloud Trace cuánto demora cada paso. La imagen debe traer el paquete que envía"
  type        = bool
  default     = false
}

variable "observar" {
  description = "Crea las métricas, el panel y los avisos de la spec 005. La imagen debe traer agente/registro.py"
  type        = bool
  default     = false
}

variable "correo_avisos" {
  description = "Correo que recibe los dos avisos. Vacío = solo métricas y panel"
  type        = string
  default     = ""
}
