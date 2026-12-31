# Spec 001: usar solo los recuerdos que siguen valiendo

Función: `filtrar_por_data(memorias, vigente_desde)` en `agente/memoria.py`

## Para qué
Entregar al agente solo los recuerdos que siguen valiendo con la regla actual,
para que no le responda al pasajero con información vencida.

## Decisiones
| Caso | Qué hacemos | Por qué |
|---|---|---|
| Recuerdo anterior al cambio de la regla | Se descarta | Habla de la regla vieja |
| Recuerdo del mismo día del cambio | Se usa | Ese día ya valía la regla nueva |
| Recuerdo posterior al cambio | Se usa | Nació con la regla actual |
| Recuerdo sin fecha | Se descarta | Descartarlo cuesta menos que usarlo: no se sabe si sigue valiendo, y el agente ya tiene la regla oficial |

## Criterios de aceptación
La regla vale desde el 26/10/2026.

1. Dado un recuerdo del 10/03/2025, entonces no se usa.
2. Dado un recuerdo del 26/10/2026, entonces sí se usa.
3. Dado un recuerdo del 01/11/2026, entonces sí se usa.
4. Dado un recuerdo sin fecha, entonces no se usa.
5. Dada una lista con varios recuerdos, entonces la lista original no cambia.

## Fuera de esta spec
- Buscar o guardar recuerdos.
- Decidir si el texto del recuerdo es verdadero.
- Cambiar la regla oficial.

## Cómo se comprueba
`uv run pytest -q tests/exercicio_memoria.py`
