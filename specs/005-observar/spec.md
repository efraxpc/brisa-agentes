# Spec 005: observar qué hace el agente con preguntas reales

## Para qué
Saber si el agente responde bien cuando lo usan personas, y convertir cada fallo en una prueba.

## Señales
Límites aceptados por Efrain el 31/12/2026 como punto de partida. Se revisan cuando haya 20 pedidos de personas.

| Señal | Qué avisa | Límite | Qué hacemos si se pasa |
|---|---|---|---|
| % `sem_regra` | Faltan temas, o el agente no reconoce la pregunta (P3) | Más de 30 % | Buscar qué tema falta y escribir su spec |
| % `precisa_revisao` | El agente falló dos veces y se rindió (P4) | Más de 5 % | Reproducir el fallo y corregirlo |
| Tiempo por pedido, mediana | El agente se volvió lento | Más de 10 s | Abrir el rastro y ver qué paso tarda |

**De dónde salen los límites:** el tiempo típico medido en la spec 002 es 5,7 s. Los otros dos no tienen historia todavía; se ajustan con los primeros datos.

## Decisiones
| Caso | Qué hacemos | Por qué |
|---|---|---|
| Qué se registra | Estado, tema, intentos, segundos, origen, versión y enlace al rastro | Alcanza para las tres señales |
| Texto de la pregunta, de la respuesta o del rechazo | Nunca se registra | Constitución, punto 5 |
| Código de la persona | Tampoco se registra | Ninguna señal lo necesita |
| Nuestras pruebas contra el agente publicado | Se marcan como `teste` y no cuentan en las señales | Mezcladas, esconderían el uso real |
| Menos de 20 pedidos de personas | Se muestran los números, sin decir si están bien o mal | Con pocos datos, un solo caso mueve mucho el % |
| El registro falla | El pasajero recibe su respuesta igual | Medir no puede romper el servicio |
| El agente se cae y no llega a responder | Lo cuenta Cloud Run como error 5xx | Nuestro registro se escribe al final y no lo vería |
| Ejecutar en este PC | No registra nada | Ensuciaría las evaluaciones |
| Avisos por correo | Solo dos: 3 o más `precisa_revisao` de personas, o 3 o más errores 5xx, en 6 horas | Muchos avisos terminan ignorados |

## Criterios de aceptación
1. Dado un pedido que termina en cualquiera de los cuatro estados, entonces queda un registro y solo uno.
2. Dado ese registro, entonces tiene solo los campos de la lista, sin texto ni código de la persona.
3. Dada una segunda pregunta en la misma conversación, entonces su registro no hereda los intentos ni el tema de la primera.
4. Dado un fallo al registrar, entonces la respuesta llega igual.
5. Dados registros de personas y de pruebas, entonces las señales cuentan solo los de personas.
6. Dados menos de 20 pedidos de personas, entonces la revisión no da veredicto.
7. Con `observar = false`, Terraform no crea nada nuevo.
8. Dado un pedido al agente publicado, entonces aparece en el panel.

## La rutina de cada semana
Está en [docs/RUTINA_OBSERVAR.md](../../docs/RUTINA_OBSERVAR.md).

## Fuera de esta spec
- Guardar preguntas reales o agregar un botón para reportar un problema. La constitución 1.0 no permite guardar el texto; habría que cambiarla primero.
- Saber si una respuesta era correcta. Eso lo miden las evaluaciones.
- Señales de la memoria: van en la spec 003.

## Lo aprendido
Se llena después de publicar.
