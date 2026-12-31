# Plan 002: mover la nube a us-central1

## Idea en una frase
Guardar lo que importa, crear todo en la región nueva con Terraform en dos pasos y comprobar que responde igual.

## Lo que descubrimos al planear
- Terraform borra 10 recursos y crea 10.
- **No se pueden tener las dos regiones completas a la vez.** La base `(default)` de Firestore, el dataset `passageiro` y el bucket tienen un nombre único. Hay que borrar los de São Paulo para crear los nuevos.
- El repositorio de imágenes también se borra. Sin una copia previa, no habría nada que publicar.
- `gcp/perguntar.py` tiene São Paulo escrito a mano.
- El servicio nuevo incluirá el arreglo de métricas que estaba pendiente.

## Archivos que cambian
| Archivo | Cambio | Criterio |
|---|---|---|
| `infra/variables.tf` | La región por defecto pasa a `us-central1` | 1, 6 |
| `infra/terraform.tfvars` (no va a git) | Las direcciones de las dos imágenes | 1 |
| `infra/terraform.tfvars.example` | La dirección de ejemplo | 1 |
| `gcp/perguntar.py` | La región sale de una variable `REGIAO` | 1, 4 |

## Los dos pasos de Terraform
1. **Base:** región nueva y sin imágenes. Borra São Paulo y crea la base en Iowa. Aquí empieza el tiempo sin servicio.
2. **Servicios:** con las imágenes ya copiadas. Crea el agente y la pantalla. Aquí termina.

Son dos porque Cloud Run necesita la imagen, y la imagen necesita el repositorio nuevo.

## ¿Respeta la constitución?
| Regla | ¿Cumple? | Cómo |
|---|---|---|
| Toda la infraestructura en Terraform | Sí | Los comandos sueltos solo copian datos e imágenes |
| `apply` solo con el plan aprobado | Sí | Efrain aprueba dos veces, una por paso |
| No mezclar versiones con otros cambios | Sí | Misma imagen, mismo Python |
| Todo agente es privado | Sí | Se conservan los permisos y la lista de personas |

## Alternativas descartadas
- **Tener las dos regiones y cambiar al final:** exige otro proyecto u otros nombres. Es más seguro, pero es mucho trabajo para un solo usuario. En un sistema con clientes reales sería la opción correcta.
- **Construir las imágenes de nuevo:** gasta créditos de Claude y puede cambiar el resultado.

## Costo
La copia y los servicios deberían costar centavos. Las evaluaciones de antes y después usan créditos de la API de Claude.

## Riesgos
| Riesgo | Qué hacemos |
|---|---|
| Un nombre borrado tarda unos minutos en quedar libre | Esperar y repetir el mismo paso |
| La pantalla no deja entrar | Revisar la lista y el acceso de Google en la región nueva |
| La copia de datos o imágenes quedó mal | No se borra nada hasta comprobarla |

## Cómo volver atrás
Correr los mismos dos pasos con `southamerica-east1` y las copias guardadas. No es inmediato: también se borra y se crea otra vez.
