# Tareas 005: observar qué hace el agente con preguntas reales

Las marcadas con 🔴 cambian la nube y necesitan el OK de Efrain.

## Decidir
- [x] T1. Efrain confirma o cambia los tres límites y los dos avisos

## Construir (la nube no cambia)
- [x] T2. Escribir las pruebas del registro y verlas fallar → criterios 1 a 4
- [x] T3. Escribir `agente/registro.py` y conectarlo → criterios 1 a 4
- [x] T4. Escribir la revisión semanal, con sus pruebas → criterios 5 y 6
- [x] T5. Escribir el panel y los avisos en Terraform, con sus pruebas → criterio 7
- [x] T6. Probar el agente completo en este PC, con Claude de verdad → criterios 1 y 2

## Publicar: camino mínimo
Decisión de Efrain, 31/12/2026: publicar lo mínimo y mejorar desde ahí. Se queda en São Paulo.

- [x] T7. Evaluar esta versión en este PC: camino correcto en 32 de 32 pedidos, y el juez aprueba las 3 preguntas con respuesta ideal
- [x] T7b. Revisión humana, sin ver la nota del juez (01/01/2027). Efrain: G01 5, G02 5, G03 5. Juez: G01 5, G02 4, G03 5. Coinciden en aprobar las 3. Las leyó resumidas en español, con enlace al texto completo
- [x] T8. 🔴 Crear la imagen del agente. Repite las evaluaciones en la nube y gasta créditos de Claude → criterio 1
- [x] T8b. 🔴 Publicar esa imagen en São Paulo. La pantalla no cambia → criterio 1. Publicada el 01/01/2027 (hora de Brasil): imagen `b747e2e`, revisión `00003-8fl`

## Después, de a una mejora
- [ ] T9. 🔴 Aplicar el panel y los avisos con `observar = true` → criterio 8
- [ ] T10. 🔴 Si se aplica desde GitHub: dar a `github-aplicar` permiso para métricas, paneles y avisos
- Terminar la spec 003: la ficha ya va en el agente, pero no se usa hasta que la pantalla la envíe. Incluye borrar el texto de cada pregunta al responder
- Las 9 respuestas ideales que faltan
- Migrar la región (spec 002) y publicar desde GitHub (spec 004)

## Comprobar
- [ ] T11. Hacer una pregunta desde la pantalla y ver su registro con `gcp.revisar_sinais`
- [ ] T12. Hacer la primera revisión semanal y escribir "Lo aprendido"

## Resultado de la publicación
- Dos preguntas de prueba: una terminó en `ok` (5,64 s) y otra en `sem_regra` (0,94 s). Las dos dejaron su registro, marcado como `teste`.
- Con el agente apagado, la primera respuesta llegó en 23,7 s. El registro no cuenta ese arranque, como prevé el plan.
- El texto de las preguntas no aparece en los registros.
- El agente sigue privado: sin permiso responde 403. Terraform no tiene cambios pendientes.
- **Falta:** una pregunta desde la pantalla, que debe quedar marcada como `pessoa`.
