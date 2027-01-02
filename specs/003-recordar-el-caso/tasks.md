# Tareas 003: recordar el caso durante la conversación

Una a la vez. Las marcadas con 🔴 cambian la nube y necesitan el OK de Efrain.

## Revisar
- [x] T1. Efrain lee el plan y lo acepta o lo cambia

## Construir (la nube no cambia)
- [x] T2. Escribir las conversaciones de prueba, con C12, y verlas fallar → criterios 1 y 7
- [x] T3. Pruebas y código de la ficha: lista cerrada y juntar datos → criterios 2, 4 y 5
- [x] T4. El agente usa la ficha y dice qué recordó → criterios 1 y 3
- [ ] T5. El agente pregunta si es otro vuelo → criterio 7
- [ ] T6. Enviar la ficha y borrar la sesión al terminar → criterios 6 y 9
- [ ] T7. La pantalla muestra la ficha y permite borrarla → criterios 6 y 8
- [ ] T8. El registro marca las preguntas de seguimiento → señales
- [ ] T9. Repetir las evaluaciones de hoy y comparar → criterio 10

## Publicar, después de la spec 005
- [ ] T10. 🔴 Crear y publicar las imágenes del agente y de la pantalla. Gasta créditos de Claude
- [ ] T11. Probar una conversación en la pantalla publicada → criterios 1, 7 y 8
- [ ] T12. Mirar las señales durante una semana y escribir "Lo aprendido"

## Punto de partida (en este PC, 31/12/2026)
`uv run python -m avaliacao.comparar local --fase conversas`, con el agente sin memoria:

| Conversaciones | Resultado | Qué muestra |
|---|---|---|
| V01, V02, V04, V09 y C12 | Fallan | Olvida lo que la persona ya dijo |
| V03 | Falla | Promete hotel a quien vive en la ciudad |
| V07 y V08 | Fallan | No pregunta si es otro vuelo |
| V05, V06 y V10 | Pasan la revisión por código | Son de control: deben seguir pasando. V06 tuvo nota 3 del juez; las otras dos, 5 |

**Meta:** las 11 pasan la revisión por código y tienen 4 o más del juez. V07 y V08 no usan al juez: basta con que pregunte.

## Después de T4 (una corrida, en este PC, 31/12/2026)
| Conversaciones | Antes | Ahora |
|---|---|---|
| Olvidaba lo dicho: V01, V02, V04, V09 y C12 | Fallaban | Pasan, con 4 o 5 del juez |
| V03, quien vive en la ciudad | Prometía hotel | Ya no: ofrece el transporte a su casa. Nota 5 |
| De control: V05, V06 y V10 | Pasaban | Siguen pasando, con 4 o 5 |
| Otro vuelo: V07 y V08 | Fallaban | Siguen fallando: es la tarea T5 |
