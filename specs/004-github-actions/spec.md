# Spec 004: probar y publicar con GitHub Actions

El número 003 queda reservado para la memoria en el agente publicado.

## Para qué
Que cada cambio se pruebe solo, y que la nube cambie únicamente con un plan que Efrain aprobó.

## Decisiones
| Caso | Qué hacemos | Por qué |
|---|---|---|
| Cómo entra GitHub a Google Cloud | Con un permiso temporal, sin clave guardada (Workload Identity Federation) | Una clave se puede filtrar |
| Quién calcula y quién aplica | Dos cuentas: una solo mira, otra cambia | Un error en un pull request no puede tocar la nube |
| Qué se ve en GitHub | Qué recursos cambian y cuántos. El plan completo queda en un bucket privado | El repositorio es público y el plan trae correos e identificadores |
| Quién aprueba | Efrain, en el ambiente `produccion` | Es la regla 4 de la constitución |
| Las evaluaciones con Claude | No corren en GitHub por ahora | Gastan créditos; ya corren en Cloud Build antes de publicar la imagen |

## Criterios de aceptación
1. Dado un pull request, entonces corren las pruebas de Python y de Terraform sin entrar a la nube.
2. Dada una prueba que falla, entonces el pull request no se puede unir a `main`.
3. Dado un pull request que cambia `infra/`, entonces muestra cuántos recursos se crean, cambian y borran.
4. Dado un cambio unido a `main`, entonces nada se aplica hasta que Efrain aprueba.
5. Dado un plan aprobado, entonces se aplica ese mismo plan, no uno nuevo.
6. Dado otro repositorio, entonces Google rechaza la conexión.
7. Ningún registro público muestra correos, identificadores privados ni claves.

## Fuera de esta spec
- Publicar imágenes nuevas del agente.
- Un ambiente de prueba separado.
- Migrar la región: es la spec 002, que después usará este camino.

## Lo aprendido
Se llena al terminar.
