# Spec 002: mover la nube a us-central1

Decisión y motivo: [ADR 002](../../docs/adr/002-region-de-la-nube.md)

## Para qué
Que todo corra en `us-central1`, sin perder datos y sin que el agente responda peor.

## Decisiones
| Caso | Qué hacemos | Por qué |
|---|---|---|
| Las 6 filas de evaluaciones | Se guardan antes y se vuelven a cargar | Son el historial para saber si el agente empeora |
| La base de recuerdos (Firestore) | Se crea de nuevo, sin copiar nada | Está vacía |
| El código que Cloud Build recibió | No se copia | Se borra solo a los 7 días |
| La versión del agente | Se usa la misma imagen que hoy | Si algo cambia, sabremos que fue la región |
| La dirección de la pantalla | Cambia | Depende de la región |
| Tiempo sin servicio | <mark>PENDIENTE 1</mark> ¿cuánto se acepta? Propuesta: hasta 1 hora | Hoy lo usa una sola persona |
| Demora extra por la distancia | <mark>PENDIENTE 2</mark> ¿cuánta se acepta? Propuesta: 1 segundo más, en promedio | El modelo ya tarda varios segundos |

## Criterios de aceptación
1. Dado el agente publicado, cuando recibe una pregunta, entonces responde desde `us-central1`.
2. Dada una cuenta de la lista, cuando abre la pantalla nueva, entonces entra. Una cuenta fuera de la lista no entra.
3. Dadas las 6 filas de evaluaciones, entonces existen en la región nueva con los mismos valores.
4. Dados los mismos casos de prueba, entonces no falla ninguno que antes pasaba.
5. Dada la demora media de antes, entonces la nueva cumple el límite del PENDIENTE 2.
6. Al terminar, no queda ningún recurso de este proyecto en São Paulo.

## Cómo se evalúa
- Pruebas de código y de Terraform.
- Los mismos casos contra el agente publicado, antes y después: `avaliacao.comparar cloud_run`.

## Fuera de esta spec
- Cambiar lo que el agente responde.
- Pasar a Python 3.15. Es otro cambio: la constitución pide no mezclarlos.
- Crear algo en Agent Runtime.

## Lo aprendido
Se llena después de migrar.
