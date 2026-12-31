# Tareas 002: mover la nube a otra región

Una a la vez. Las marcadas con 🔴 cambian la nube y necesitan el OK de Efrain.

## Preparar (la nube no cambia)
- [ ] T1. Elegir la región. Si no es Iowa, escribir un ADR nuevo que reemplace al 002
- [x] T2. Correr los casos contra el agente actual y guardar respuestas y tiempos → criterios 4 y 5
- [x] T3. Guardar las 6 filas de BigQuery en un archivo y contarlas → criterio 3
- [x] T4. Guardar las dos imágenes y comprobar que son las publicadas → criterio 1
- [x] T5. Escribir una prueba para la región de `gcp/perguntar.py`, verla fallar y corregirlo → criterio 1
- [x] T6. Preparar Terraform para varias regiones y pasar sus pruebas → criterio 6

## Migrar
- [ ] T7. 🔴 Paso A: reorganizar. Comprobar que São Paulo responde → criterio 6
- [ ] T8. 🔴 Paso B: mover la base. Comprobar que São Paulo responde → criterio 6
- [ ] T9. 🔴 Subir las dos imágenes y cargar las 6 filas. Comparar con lo guardado → criterio 3
- [ ] T10. 🔴 Paso C: encender la región nueva → criterio 1

## Comprobar, con las dos encendidas
- [ ] T11. Hacer una pregunta al agente nuevo y abrir su rastro → criterio 1
- [ ] T12. Entrar a la pantalla nueva con una cuenta de la lista y probar con otra que no está → criterio 2
- [ ] T13. Repetir los casos de T2 en la región nueva y comparar → criterios 4 y 5

## Cerrar
- [ ] T14. 🔴 Paso D: apagar São Paulo. Comprobar que la nueva responde → criterio 6
- [ ] T15. Buscar restos en São Paulo → criterio 7
- [ ] T16. Escribir "Lo aprendido", marcar la migración como hecha en el ADR y corregir "Hoy falta" en la constitución

## Punto de partida (São Paulo, 31/12/2026)
| Medida | Valor |
|---|---|
| Casos con respuesta ideal | 3 de 3 |
| Casos complejos | 11 de 12. Falla C12, un límite ya conocido |
| Nota media del juez | 4,57 en 14 respuestas |
| Tiempo típico | 5,7 s |
| Primera pregunta, con el agente apagado | 39,5 s |
