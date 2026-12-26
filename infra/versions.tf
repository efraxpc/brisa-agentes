terraform {
  required_version = ">= 1.9"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 8.12"
    }
  }
  # El estado queda en este PC. Para trabajar en equipo, pásalo a un bucket:
  # backend "gcs" { bucket = "..." }
}

provider "google" {
  project               = var.projeto
  region                = var.regiao
  billing_project       = var.projeto
  user_project_override = true
}
