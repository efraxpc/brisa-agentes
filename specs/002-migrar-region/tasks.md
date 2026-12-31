# Tareas 002: mover la nube a us-central1

Una a la vez. Las marcadas con 🔴 cambian la nube y necesitan el OK de Efrain.

## Preparar (la nube no cambia)
- [ ] T1. Cerrar los dos PENDIENTE de la spec
- [ ] T2. Correr los casos contra el agente actual y guardar respuestas y tiempos → criterios 4 y 5
- [ ] T3. Guardar las 6 filas de BigQuery en un archivo y contarlas → criterio 3
- [ ] T4. Guardar las dos imágenes y comprobar que son las publicadas → criterio 1
- [ ] T5. Escribir una prueba para la región de `gcp/perguntar.py`, verla fallar y corregirlo → criterio 1
- [ ] T6. Cambiar la región en Terraform y correr sus pruebas → criterio 6
- [ ] T7. Leer el plan del primer paso: solo deben aparecer los recursos esperados

## Migrar
- [ ] T8. 🔴 Aplicar la base. **Empieza el tiempo sin servicio** → criterio 6
- [ ] T9. 🔴 Subir las dos imágenes al repositorio nuevo → criterio 1
- [ ] T10. 🔴 Aplicar los servicios. **Termina el tiempo sin servicio** → criterios 1 y 2
- [ ] T11. 🔴 Cargar las 6 filas y comparar con el archivo → criterio 3

## Comprobar
- [ ] T12. Hacer una pregunta al agente y abrir su rastro → criterio 1
- [ ] T13. Entrar a la pantalla con una cuenta de la lista y probar con otra que no está → criterio 2
- [ ] T14. Repetir los casos de T2 y comparar → criterios 4 y 5
- [ ] T15. Buscar restos en São Paulo → criterio 6
- [ ] T16. Escribir "Lo aprendido", marcar la migración como hecha en el ADR 002 y corregir "Hoy falta" en la constitución
