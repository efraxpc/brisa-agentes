# Plan 002: mover la nube a otra región

## Idea en una frase
Encender el agente y la pantalla en la región nueva, probarlos con la vieja todavía encendida y apagar la vieja al final.

## Medición de la demora
Ida y vuelta desde São Paulo, el 31/12/2026. Mediana de 14 pedidos, repetida 3 veces. Es solo la red, sin el agente.

| Región | Demora | Precio de Cloud Run |
|---|---|---|
| São Paulo | 8 ms | 1,4 veces el base, por pedido |
| `us-east4` (Virginia) | 123 ms | base |
| `us-east1` (Carolina del Sur) | 126 ms | base |
| `us-central1` (Iowa) | 148 ms | base |

Entre Iowa y Carolina del Sur hay unos 22 ms por viaje. Una persona casi no lo nota, porque el modelo tarda segundos.

## Lo que descubrimos al planear
- La primera versión de este plan apagaba todo antes de encender lo nuevo. No hacía falta: Cloud Run permite el mismo nombre en dos regiones.
- La base de Firestore, el dataset y el bucket sí tienen nombre único. Se borran y se crean, pero el agente y la pantalla no los usan para responder.
- El repositorio de imágenes también se reemplaza. Cloud Run guarda su propia copia de la imagen mientras la usa, así que la región vieja sigue funcionando.
- El arreglo de métricas pendiente actualiza el agente actual. Va primero y aparte, para que no se cruce con el cambio de repositorio.
- `gcp/perguntar.py` tiene São Paulo escrito a mano.

## Los cuatro pasos de Terraform
| Paso | Qué hace | ¿Hay servicio? |
|---|---|---|
| A. Reorganizar | Permite varias regiones y aplica el arreglo de métricas. Cambia 1 recurso | Sí, en São Paulo |
| B. Base | Mueve Firestore, BigQuery, bucket y repositorio. Reemplaza 5 | Sí, en São Paulo |
| C. Encender la nueva | Crea agente, pantalla y permisos. Agrega 5, no borra nada | Sí, en las dos |
| D. Apagar la vieja | Borra los 5 de São Paulo | Sí, en la nueva |

Los pasos A, B y C se simularon con `terraform plan`, cada uno desde el estado de hoy. No se aplicó nada.

## Archivos que cambian
| Archivo | Cambio | Criterio |
|---|---|---|
| `infra/main.tf`, `infra/tela.tf`, `infra/outputs.tf` | El agente y la pantalla se crean una vez por cada región de una lista | 1, 6 |
| `infra/variables.tf` | Nueva variable `servicos`: región e imágenes. Cambia la región por defecto | 1, 7 |
| `infra/tests/plano.tftest.hcl` | Las pruebas usan la lista de regiones | 6 |
| `infra/terraform.tfvars` (no va a git) y su ejemplo | Regiones e imágenes | 1 |
| `gcp/perguntar.py` | La región sale de una variable `REGIAO` | 1, 4 |

## ¿Respeta la constitución?
| Regla | ¿Cumple? | Cómo |
|---|---|---|
| Toda la infraestructura en Terraform | Sí | Los comandos sueltos solo copian datos e imágenes |
| `apply` solo con el plan aprobado | Sí | Efrain aprueba cada paso |
| No mezclar versiones con otros cambios | Sí | Misma imagen, mismo Python |
| Todo agente es privado | Sí | La región nueva lleva los mismos permisos y la misma lista |

## Alternativas descartadas
- **Apagar y volver a encender:** menos cambios en Terraform, pero deja un rato sin servicio y volver atrás es lento.
- **Otro proyecto de Google Cloud:** también evita el corte, pero obliga a repetir permisos, acceso y presupuesto.
- **Construir las imágenes de nuevo:** gasta créditos de Claude y puede cambiar el resultado.

## Costo
Las dos regiones encendidas a la vez deberían costar centavos, porque quedan en cero cuando nadie pregunta. Las evaluaciones de antes y después usan créditos de la API de Claude.

## Riesgos
| Riesgo | Qué hacemos |
|---|---|
| Un nombre borrado tarda unos minutos en quedar libre | Esperar y repetir el paso B. El agente sigue respondiendo |
| El permiso de la pantalla nueva tarda en activarse | No se apaga la vieja hasta entrar en la nueva |
| Una copia quedó mal | No se borra nada hasta comprobarla |

## Cómo volver atrás
- **Antes del paso D:** seguir usando São Paulo y quitar la región nueva de la lista.
- **Después del paso D:** agregar São Paulo otra vez a la lista, con las imágenes guardadas.
