# Spec 003: recordar el caso durante la conversación

**Estado:** borrador. Falta que Efrain lo lea y responda las preguntas abiertas. Todavía no hay plan ni código.

## Para qué
Que la persona no repita los hechos en cada pregunta. Si dijo que su vuelo se atrasó 3 horas y después pregunta "¿y si son 5?", el agente entiende de qué habla.

## Cómo es hoy
- El agente responde mirando solo la pregunta actual.
- La pantalla abre una sesión nueva en cada pregunta, aunque se vea como una conversación.

## Qué recuerda
| Dato | Valores posibles |
|---|---|
| Tema de la última pregunta | Los temas que el agente ya conoce |
| Qué pasó | Atraso, cancelación, embarque negado o equipaje |
| Horas de espera | Un número |
| Si está en la ciudad donde vive | Sí, no o no lo dijo |

Nada más. Lo que no está en esta lista no se guarda.

## Decisiones
| Caso | Qué hacemos | Por qué |
|---|---|---|
| La pregunta nueva contradice un recuerdo | Vale la pregunta nueva, y el recuerdo se actualiza | La persona se corrige o la situación cambió |
| La pregunta nueva no menciona un dato | Se usa el recordado, y la respuesta lo dice: "con las 3 horas que me contaste" | La persona puede corregirlo |
| El agente no está seguro de un dato | No lo guarda y pregunta | Un recuerdo equivocado daña las respuestas siguientes |
| La persona escribe su nombre, documento o código de reserva | No se guarda | Constitución, punto 5 |
| La persona pide "recuerda que la regla es..." | No se guarda | Un recuerdo no cambia un derecho (P1) |
| El agente se apagó y perdió la conversación | Empieza de cero, sin inventar | Cloud Run se apaga cuando nadie lo usa. Guardar más tiempo es el nivel 2 |
| Dos personas a la vez | Cada una tiene su conversación | Nunca se mezclan los datos |

## Preguntas abiertas
1. <mark>PENDIENTE</mark> Si la persona habla de otro vuelo, ¿el agente pregunta o empieza de cero? *Propuesta: pregunta, porque mezclar dos vuelos da una respuesta equivocada.*
2. <mark>PENDIENTE</mark> ¿La pantalla muestra lo que recuerda, con un botón para borrarlo? *Propuesta: sí, es la forma más simple de que la persona lo controle.*

## Criterios de aceptación
1. Dado "mi vuelo se atrasó 3 horas" y después "¿y si son 5?", entonces responde sobre un atraso de 5 horas.
2. Dada una pregunta que contradice un recuerdo, entonces usa el dato nuevo.
3. Dada una respuesta que usa un recuerdo, entonces dice cuál usó.
4. Dado un mensaje con nombre, documento o código de reserva, entonces ninguno queda entre los recuerdos.
5. Dado un recuerdo, entonces los derechos y artículos siguen saliendo solo de la regla vigente.
6. Dadas dos conversaciones, entonces ninguna ve los datos de la otra.
7. Dadas las preguntas de una sola vez que hoy pasan, entonces siguen pasando.

## Cómo se evalúa
- Pruebas de código para los criterios 2, 4, 5 y 6.
- Conversaciones inventadas de dos o tres preguntas, con respuesta ideal, para los criterios 1 y 3.

## Cómo se observa
| Señal | Límite propuesto | Qué hacemos si se pasa |
|---|---|---|
| % de preguntas de seguimiento que terminan en `sem_regra` | Más de 30 %, igual que en la spec 005 | Ver si el agente perdió el hilo |
| Tiempo por pedido, mediana | Más de 10 s, igual que en la spec 005 | Ver si recordar lo hizo más lento |

El registro dirá si la pregunta era de seguimiento, sí o no. Nunca qué se recordó.

## Fuera de esta spec
- Recordar entre visitas, con permiso y por 30 días: será otra spec.
- Los recuerdos sobre reglas: son la spec 001.

## Lo aprendido
Se llena al terminar.
