# Plan 004: probar y publicar con GitHub Actions

## Idea en una frase
Un workflow prueba todo cambio; otro calcula el plan de Terraform, espera la aprobación y aplica ese mismo plan.

## Archivos
| Archivo | Qué hace | Criterio |
|---|---|---|
| `.github/workflows/pruebas.yml` | Pruebas de Python y Terraform. No entra a la nube | 1, 2 |
| `infra/github/` | La conexión: bucket del estado, identidad de GitHub y dos cuentas | 4, 6 |
| `.github/workflows/infra.yml` | Plan, espera y aplicación. Se crea cuando exista la conexión | 3, 4, 5, 7 |
| `infra/versions.tf` | El estado pasa del PC al bucket privado | 3 |

## Las dos cuentas
| Cuenta | Quién la usa | Qué puede hacer |
|---|---|---|
| `github-plan` | Cualquier workflow de este repositorio | Leer el proyecto y guardar un plan |
| `github-aplicar` | Solo el ambiente `produccion`, desde `main` | Cambiar los recursos del agente. No puede nombrarse dueña del proyecto |

## Por qué la conexión va aparte
Si estuviera en `infra/`, el workflow podría cambiar sus propios permisos. Efrain la aplica desde su PC, y casi nunca cambia.

## ¿Respeta la constitución?
| Regla | ¿Cumple? | Cómo |
|---|---|---|
| Ninguna clave en el repositorio | Sí | GitHub recibe permisos temporales |
| Toda la infraestructura en Terraform | Sí | También la conexión |
| `apply` solo con el plan aprobado | Sí | El ambiente `produccion` espera a Efrain |

## Alternativas descartadas
- **Clave JSON guardada en GitHub:** más fácil, pero no vence sola y se puede filtrar.
- **Una sola cuenta:** cualquier rama podría cambiar la nube.
- **Cloud Build para todo:** ya se usa para la imagen, pero la aprobación y las pruebas quedarían lejos del pull request.

## Costo
GitHub Actions es gratis en repositorios públicos. El bucket guarda archivos muy pequeños.

## Riesgos
| Riesgo | Qué hacemos |
|---|---|
| El estado se daña al moverlo | Copia antes; el bucket guarda versiones |
| Un registro público muestra datos privados | Se publica solo el resumen; se revisa el primer registro |
| La cuenta que aplica tiene muchos permisos | Solo se usa desde `main` y con aprobación |
| Falta un permiso | El plan falla sin cambiar nada; se agrega ese permiso |

## Cómo volver atrás
Borrar los workflows y volver a aplicar desde el PC. El estado se puede traer de vuelta con `terraform init -migrate-state`.
