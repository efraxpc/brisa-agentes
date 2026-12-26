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
  description = "api = Claude con tu clave de Anthropic. gcp = Claude en Model Garden, cobrado por Google"
  type        = string
  default     = "api"
  validation {
    condition     = contains(["api", "gcp"], var.cerebro)
    error_message = "Usa api o gcp."
  }
}

variable "imagem" {
  description = "Imagen del agente. Vacía = Cloud Run no se crea"
  type        = string
  default     = ""
}
