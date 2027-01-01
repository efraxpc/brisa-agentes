# Rutina semanal: mirar, entender y corregir

Una vez por semana. Las señales y sus límites están en la [spec 005](../specs/005-observar/spec.md).

1. **Mirar.** `uv run python -m gcp.revisar_sinais` muestra las señales de los últimos 7 días.
2. **Elegir un fallo.** Uno solo, el que más se repite.
3. **Entender.** Abrir su rastro en Cloud Trace: muestra qué pasos recorrió, no qué preguntaron.
4. **Reproducir.** Escribir una pregunta inventada que provoque el mismo fallo. Nunca copiar la de una persona.
5. **Convertirla en prueba.** Antes de corregir, verla fallar.
6. **Corregir.** Si la spec no decía qué hacer, primero se cambia la spec.
7. **Anotar** en "Lo aprendido" de la spec que corresponda.

## Dónde va la prueba
| Qué falló | Dónde |
|---|---|
| Entendió mal o siguió el camino equivocado | `dados/pedidos_capa2.json` |
| La respuesta es incorrecta o incompleta | `dados/golden_set.json` |
| Un error del código | `tests/` |

Si no hay fallos, se anota "sin cambios" y listo.
