variable "projeto" {
  description = "ID de un proyecto PERSONAL de GCP, nunca de un cliente o empleador"
  type        = string
}

variable "conta_faturamento" {
  description = "ID de la cuenta de facturación (XXXXXX-XXXXXX-XXXXXX)"
  type        = string
}

variable "repositorio_id" {
  description = "Número del repositorio: gh api repos/DUEÑO/NOMBRE -q .id"
  type        = string
  validation {
    condition     = can(regex("^[0-9]+$", var.repositorio_id))
    error_message = "Es un número, no el nombre."
  }
}

variable "regiao_estado" {
  description = "Dónde se guarda el estado de Terraform (ADR 002)"
  type        = string
  default     = "us-central1"
}
