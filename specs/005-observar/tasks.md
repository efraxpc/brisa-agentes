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
- [ ] T7b. Revisión humana: Efrain pone nota a esas 3 respuestas sin ver la del juez
- [ ] T8. 🔴 Crear la imagen del agente. Repite las evaluaciones en la nube y gasta créditos de Claude → criterio 1
- [ ] T8b. 🔴 Publicar esa imagen en São Paulo. La pantalla no cambia → criterio 1

## Después, de a una mejora
- [ ] T9. 🔴 Aplicar el panel y los avisos con `observar = true` → criterio 8
- [ ] T10. 🔴 Si se aplica desde GitHub: dar a `github-aplicar` permiso para métricas, paneles y avisos
- Terminar la spec 003: la ficha ya va en el agente, pero no se usa hasta que la pantalla la envíe. Incluye borrar el texto de cada pregunta al responder
- Las 9 respuestas ideales que faltan
- Migrar la región (spec 002) y publicar desde GitHub (spec 004)

## Comprobar
- [ ] T11. Hacer una pregunta desde la pantalla y ver su registro con `gcp.revisar_sinais`
- [ ] T12. Hacer la primera revisión semanal y escribir "Lo aprendido"
