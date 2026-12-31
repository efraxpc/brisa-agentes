# Tareas 004: probar y publicar con GitHub Actions

Las marcadas con 🔴 cambian la nube y necesitan el OK de Efrain.

## Parte 1: pruebas (la nube no cambia)
- [ ] T1. Escribir `pruebas.yml` y verlo pasar en GitHub → criterio 1
- [ ] T2. Proteger `main`: sin pruebas en verde no se une → criterio 2

## Parte 2: conexión
- [x] T3. Escribir `infra/github/`, sus pruebas y leer el plan → criterio 6
- [ ] T4. 🔴 Aplicar la conexión: 31 recursos nuevos, ninguno cambia ni se borra → criterio 6
- [ ] T5. Copiar el estado de Terraform y moverlo al bucket. El plan debe dar lo mismo que antes → criterio 3

## Parte 3: plan y aplicación
- [ ] T6. Crear el ambiente `produccion`, con Efrain como aprobador y solo para `main` → criterio 4
- [ ] T7. Guardar las variables privadas como secretos de GitHub → criterio 7
- [ ] T8. Escribir `infra.yml` y abrir un pull request de prueba → criterio 3
- [ ] T9. Leer los registros públicos y buscar datos privados → criterio 7
- [ ] T10. 🔴 Primera aplicación: el paso A de la spec 002, un solo cambio → criterios 4 y 5
- [ ] T11. Escribir "Lo aprendido" y actualizar la constitución
