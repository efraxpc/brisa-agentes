variable "projeto" {
  description = "ID de un proyecto PERSONAL de GCP, nunca de un cliente o empleador"
  type        = string
}

variable "regiao" {
  description = "Región de Cloud Run, bucket y BigQuery"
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

variable "imagem" {
  description = "Imagen del agente. Vacía = Cloud Run no se crea"
  type        = string
  default     = ""
}

variable "comparar" {
  description = "true = crea también el agente en Agent Runtime para la comparación. false = lo borra"
  type        = bool
  default     = false
}
