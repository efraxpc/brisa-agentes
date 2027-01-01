# Plan 003: recordar el caso durante la conversación

## Idea en una frase
La pantalla guarda una ficha con cuatro datos y la envía con cada pregunta; el agente la usa, la actualiza y la devuelve, sin quedarse con nada.

## Lo que comprobamos antes de planear
- La sesión de ADK guarda el texto completo de la pregunta en la memoria del servicio, y hoy nadie la borra. Desaparece cuando Cloud Run se apaga, pero la constitución pide no conservarlo.
- ADK permite crear una sesión con datos iniciales y borrarla al terminar. Lo probamos en este PC.

## Cómo funciona
1. La pantalla abre una sesión con la ficha del caso y envía la pregunta.
2. `entender` (Claude) recibe la pregunta y la ficha. Devuelve el tema, los datos nuevos y si parece otro vuelo.
3. El código junta la ficha con los datos nuevos. Si hay diferencia, vale lo nuevo.
4. Si parece otro vuelo, el agente pregunta y no responde todavía.
5. `escrever` (Claude) recibe la regla y la ficha. El código agrega la frase que dice qué se recordó.
6. La pantalla recibe la ficha actualizada y borra la sesión.

## Archivos
| Archivo | Qué cambia | Criterio |
|---|---|---|
| `agente/caso.py` | Nuevo. La ficha con su lista cerrada y la función que junta los datos | 2, 4, 5 |
| `agente/esquema.py` | `Intencao` trae los datos nuevos; `Resposta` devuelve la ficha y el estado nuevo `confirmar_caso` | 1, 3, 7 |
| `agente/agent.py` | Usa la ficha y agrega el camino que pregunta por el otro vuelo | 1, 3, 7 |
| `gcp/perguntar.py` | Envía la ficha y borra la sesión, también si hubo un error | 6, 9 |
| `tela/app.py` | Guarda la ficha, la muestra y permite borrarla | 6, 8 |
| `agente/registro.py`, `gcp/revisar_sinais.py` | Marca si era una pregunta de seguimiento y reconoce el estado nuevo | señales |
| `avaliacao/comparar.py`, `dados/` | Las conversaciones de prueba llevan la ficha de una pregunta a la otra | 1, 7, 10 |

## ¿Respeta la constitución?
| Regla | ¿Cumple? | Cómo |
|---|---|---|
| Un recuerdo no cambia un derecho (P1) | Sí | Los artículos salen de la regla; la ficha solo trae hechos |
| El código decide (P5) | Sí | Claude extrae los datos; el código los valida, los junta y elige el camino |
| Recuerda el caso, no a la persona | Sí | La ficha no tiene ningún campo de texto libre |
| Nada de herramientas nuevas | Sí | No se agrega ninguna |
| Dónde corre | Cloud Run | Cada pedido sigue siendo corto y el agente no guarda estado (regla 6) |

## Alternativas descartadas
- **Guardar la conversación en la sesión de ADK:** menos cambios, pero conserva el texto de las preguntas.
- **Dar a Claude toda la conversación:** más simple, pero gasta más y puede arrastrar un error anterior o una instrucción escondida.
- **Guardar la ficha en Firestore:** solo hace falta para recordar entre visitas, que es otra spec.

## Costo
Un poco más por pedido, porque Claude lee la ficha. Se mide antes y después. La imagen nueva corre las evaluaciones y gasta créditos.

## Riesgos
| Riesgo | Qué hacemos |
|---|---|
| Claude entiende mal un dato y lo arrastra | La respuesta dice qué recordó, y la persona puede corregirlo o borrarlo |
| Pregunta demasiado por "otro vuelo" y cansa | Conversaciones de prueba donde **no** debe preguntar |
| Empeoran las preguntas simples | Repetir las evaluaciones de hoy (criterio 10) |
| Dos cambios juntos confunden la causa | Publicar primero la spec 005 y medir; después, esta |

## Cómo volver atrás
Publicar la imagen anterior del agente y de la pantalla, juntas. No hay datos guardados que migrar.
