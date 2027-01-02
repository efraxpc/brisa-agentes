# Plan 005: observar qué hace el agente con preguntas reales

## Idea en una frase
Al terminar cada pedido, el agente escribe una línea sin texto; de esas líneas salen el panel, los avisos y la revisión semanal.

## Archivos
| Archivo | Qué cambia | Criterio |
|---|---|---|
| `agente/registro.py` | Nuevo. Arma la línea y la escribe | 1, 2, 3, 4 |
| `agente/agent.py` | `finalizar`, por donde pasan los cuatro finales, llama al registro | 1 |
| `gcp/revisar_sinais.py` | Nuevo. Lee los registros y los compara con los límites | 5, 6 |
| `infra/observar.tf`, `infra/variables.tf` | Dos métricas, un panel, dos avisos y un correo. Apagado por defecto | 7, 8 |
| `tests/test_registro.py`, `tests/test_sinais.py`, `infra/tests/plano.tftest.hcl` | Las pruebas | 1 a 7 |

## Por qué no hace falta una herramienta nueva
Cloud Run ya envía a Cloud Logging lo que el agente escribe en pantalla. Una línea JSON llega con sus campos separados, y Cloud Monitoring puede contarlos.

## ¿Respeta la constitución?
| Regla | ¿Cumple? | Cómo |
|---|---|---|
| Nunca guardar preguntas ni respuestas | Sí | Lista cerrada de campos, con su prueba |
| El código decide, no el modelo (P5) | Sí | El registro no usa IA |
| Toda la infraestructura en Terraform | Sí | También el panel y los avisos |
| `apply` solo con el plan aprobado | Sí | Queda preparado, sin aplicar |
| Nada de herramientas nuevas sin motivo | Sí | No se agrega ninguna dependencia |

## Alternativas descartadas
- **Sacar las señales de los rastros:** muestran el camino, pero no el tema ni si era una prueba nuestra.
- **Guardar cada pedido en BigQuery:** sirve para mucho volumen. Hoy agrega una tabla y permisos sin necesidad.
- **Solo el panel, sin revisión semanal:** nadie convierte los fallos en pruebas.

## Costo
Con este uso debería quedar dentro de lo gratuito o costar centavos. Se confirma en la factura después de publicar. Crear la imagen nueva corre las evaluaciones y sí gasta créditos de Claude.

## Riesgos
| Riesgo | Qué hacemos |
|---|---|
| El aviso no se crea porque Google todavía no reconoce la métrica nueva | Esperar unos minutos y repetir el paso |
| La cuenta de GitHub de la spec 004 no puede crear métricas ni paneles | Darle esos permisos antes de usar ese camino (tarea T10) |
| Poco uso: los porcentajes dicen poco | Mínimo de 20 pedidos para dar veredicto |
| El tiempo no incluye el arranque del agente apagado | Se ve en Cloud Run. Medido en la spec 002: 39,5 s la primera vez |

## Cómo volver atrás
`observar = false` borra métricas, panel y avisos. Para dejar de registrar, se publica la imagen anterior.
