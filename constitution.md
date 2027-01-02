# Constitución: agente de derechos del pasajero

Reglas que valen para todo el proyecto. Cada spec, plan y tarea debe respetarlas.
Si una spec contradice este documento, se corrige la spec o se cambia primero la constitución.

Versión 1.1 · 02/01/2027

## 1. Misión
Responder dudas de los pasajeros de Brisa Aérea con la regla vigente de la ANAC y las políticas de la empresa, citando la fuente, y avisar cuando no hay una respuesta segura.

- **Para quién:** el pasajero de Brisa, directamente. Nadie revisa la respuesta antes, así que debe ser simple y prudente.
- **Qué es:** información general. No es asesoría jurídica.
- **Datos:** proyecto de estudio. Brisa Aérea es una aerolínea inventada y sus políticas también; no tiene relación con ninguna organización de nombre parecido. Ningún dato real de pasajeros, empresas o clientes.
- **Hoy falta:** el agente solo conoce las reglas de la ANAC. Las políticas de Brisa necesitan su propia spec.

## 2. Principios

| # | Regla | Por qué | Cómo se comprueba |
|---|---|---|---|
| P1 | La regla oficial manda. Un recuerdo nunca la contradice. | En el experimento, darle prioridad a recuerdos vencidos produjo 8 errores en 8 respuestas. | `avaliacao/experimento_memoria.py` |
| P2 | Cada derecho lleva su artículo, y el artículo sale de la regla recibida. | El pasajero puede verificarlo. | `problemas()` en `agente/agent.py` |
| P3 | Sin regla, el agente lo dice. No completa con lo que cree saber. | Un derecho inventado hace más daño que un "no sé". | Ruta `sem_regra`, capa 2 |
| P4 | Si falla dos veces, pasa a una persona. | Insistir gasta y no mejora. | `MAX_TENTATIVAS = 2`, `tests/test_grafo.py` |
| P5 | El modelo entiende y escribe. El código decide rutas, fechas y permisos. | El código es previsible, gratis y se puede probar. | `test_so_dois_nos_usam_ia_e_e_claude` |
| P6 | El agente informa. No compra, no cambia vuelos y no escribe peticiones. | Limita el daño de un error. | Ruta `recusado`, capa 2 |
| P7 | La política de Brisa puede mejorar un derecho de la ANAC, nunca reducirlo. | La empresa no puede dar menos que la regla oficial. | Falta crear la prueba |
| P8 | Cada cuenta de servicio (agente, pantalla, construcción, GitHub) tiene solo los permisos de su función. El agente usa una identidad propia de corta duración y no existe ninguna llave de cuenta de servicio. | Una cuenta comprometida o una llave filtrada da acceso durante meses. Limitar cada cuenta limita el daño. | Prueba que falla si Terraform crea una llave de cuenta de servicio, y revisión de permisos IAM en cada plan de Terraform |
| P9 | Cada pedido se puede atribuir a una instancia y a una versión, sin guardar texto ni código de la persona. | Permite investigar un incidente sin violar la privacidad (punto 5). | Prueba que el registro tiene los campos de la spec 005 más el ID de instancia y la versión de la plantilla de prompt |
| P10 | Toda llamada a una herramienta se niega por defecto si no está en la lista declarada del agente. | La disponibilidad de una herramienta es un permiso. Refuerza P6 y limita el daño de un error. | Prueba nueva que intenta usar una herramienta fuera de lista y debe terminar en `recusado` |

## 3. Tecnologías

| Parte | Elección | Por qué |
|---|---|---|
| Lenguaje | Python, última versión estable (hoy 3.15) | Mejoras y correcciones de seguridad |
| Agente | Google ADK, última versión estable (hoy 2.17.1), con un grafo (`Workflow`) | El camino queda visible y se puede probar |
| Modelo en este PC | Claude, con la suscripción personal | Estudiar y evaluar sin pagar por cada llamada |
| Modelo en la nube | Claude por la API, sin clave guardada | La suscripción personal no se usa dentro de una aplicación publicada |
| Nube | Google Cloud, en proyectos personales | Separados de cualquier cliente o empleador |
| Región | `us-central1` (Iowa), ver `docs/adr/002-region-de-la-nube.md` | Está entre las más baratas de Cloud Run |
| Dónde corre cada agente | Cloud Run o Agent Runtime, según la regla 6 | No todos los agentes necesitan lo mismo |
| Infraestructura | Toda en Terraform | Se puede revisar, repetir y borrar. Nada se crea a mano |
| Interfaz | Streamlit | Una pantalla simple, escrita en Python |
| Datos y pruebas | Firestore y BigQuery; `uv` y `pytest` | Es lo que el proyecto ya usa |

**Reglas**
1. "Última versión" significa la última estable que pasa todas las pruebas. Se fija en `uv.lock`, para que todos usen la misma.
2. Una versión se actualiza en un cambio aparte, nunca mezclada con una función nueva.
3. Una herramienta nueva entra solo si una spec la necesita y su plan explica por qué no basta lo que ya hay.
4. No se usa saldo de Google AI Studio.
5. Excepción a Terraform: la primera activación del acceso con Google (IAP) se hace en la consola, porque el proyecto no tiene organización.

6. Cada agente elige dónde corre en su `plan.md`, con el porqué (ver `docs/adr/001-donde-corre-cada-agente.md`):
   - **Cloud Run:** pedidos cortos, control del contenedor, pantalla propia o piezas que no son agentes.
   - **Agent Runtime:** conversaciones con sesión administrada por Google, o tareas largas que deben conservar su estado.
   - Si los dos sirven, se comparan costo, tiempo y trabajo de mantenimiento antes de elegir.
7. Un agente se separa en otro servicio solo si hay un motivo. Entre servicios, el estado de la sesión no se comparte: lo necesario viaja en el mensaje.

**Hoy falta:** las imágenes de Cloud Run y Cloud Build todavía usan Python 3.12. Hay un solo agente, en Cloud Run; en Agent Runtime todavía no hay nada creado. Lo publicado sigue en São Paulo hasta hacer la migración.
**Identidad (decisión):** no se usa identidad SPIFFE por instancia, delegación OAuth ni perímetro VPC-SC, porque ninguna spec los necesita (regla 3). Se reabren si llega un segundo agente, si un agente consulta datos del pasajero, o antes de atender pasajeros reales junto con la revisión de la LGPD.

## 4. Calidad: cuándo se puede publicar
1. Pasan todas las pruebas de código.
2. Al menos el 90 % de los pedidos sigue el camino correcto.
3. El juez da 4 o más en cada pregunta del golden set.
4. Una persona revisó una muestra sin ver la nota del juez.

**Si una capa falla, no se publica.** Se corrige y se repiten todas las pruebas, no solo la que falló: un arreglo puede romper otra cosa.

**Hoy falta:** 9 de las 12 respuestas ideales y la revisión humana. La capa 4 todavía no bloquea sola la publicación: por ahora la regla se cumple a mano.

## 5. Seguridad y privacidad
- Ninguna clave en el código, en el repositorio ni en Terraform.
- Todo agente es privado, corra en Cloud Run o en Agent Runtime. A la pantalla solo entran las cuentas de la lista.
- Los rastros guardan pasos y tiempos, nunca el texto de la pregunta o la respuesta.
- El registro de cada pedido guarda solo los campos que lista la spec 005. Tampoco lleva texto ni el código de la persona.
- **El agente recuerda el caso, no a la persona:**
  - *En la conversación:* solo hechos de una lista cerrada, como el tipo de problema o las horas de espera. Se borran al terminar.
  - *Entre visitas:* solo si la persona da permiso. El caso abierto y cómo prefiere la respuesta, por 30 días como máximo. Puede verlo y borrarlo cuando quiera.
  - *Nunca:* nombre, documentos, código de reserva, datos de salud ni el texto de lo que escribió.
  - Un recuerdo nunca cambia un derecho: manda la regla oficial (P1).
  - Se prueba con casos inventados. Antes de atender pasajeros reales hay que revisar la LGPD.

## 6. Cómo trabajamos
1. Primero la spec, después el código. Cada función tiene su carpeta en `specs/`.
2. La IA no decide en silencio: si falta algo en la spec, pregunta.
3. Una persona lee los cambios antes de aceptarlos.
4. `terraform apply` solo después de leer el plan y aprobarlo.
5. Todo error encontrado se convierte en una prueba antes de corregirlo.
6. Toda spec que cambie lo que hace el agente dice cómo se observa: qué señal se mira, cuál es su límite y qué se hace si se pasa.
7. Las señales se revisan una vez por semana (ver `docs/RUTINA_OBSERVAR.md`). Muestran el problema; el cambio se decide en la spec.
8. Una tarea está terminada solo cuando cumple los criterios de su spec, pasan las pruebas afectadas, los documentos están al día y queda evidencia guardada. Lo que no se pudo probar se escribe, con su riesgo.

## 7. Cómo cambia este documento
Se anota qué cambió, por qué y la versión nueva. Después se revisa qué specs quedan afectadas.

| Versión | Fecha | Cambio |
|---|---|---|
| 0.1 | 31/12/2026 | Primer borrador, a partir de lo que el proyecto ya hace |
| 0.2 | 31/12/2026 | El agente atiende a una sola aerolínea, inventada, para que el caso sea concreto. Se propone P7 |
| 0.3 | 31/12/2026 | Se acepta P7: con dos fuentes, hay que saber cuál manda |
| 0.4 | 31/12/2026 | Tecnologías: últimas versiones estables, toda la infraestructura en Terraform y Claude separado entre este PC y la nube |
| 0.5 | 31/12/2026 | Los agentes pueden correr en Cloud Run o en Agent Runtime, con una regla para elegir |
| 0.6 | 31/12/2026 | La región pasa de São Paulo a us-central1, por precio |
| 0.7 | 31/12/2026 | Se observa el uso real: cada spec define sus señales y se revisan cada semana. Las pruebas solo detectan lo que alguien previó |
| 0.8 | 31/12/2026 | Si una capa de calidad falla, no se publica. Sin esta regla, los mínimos eran solo una recomendación |
| 1.0 | 31/12/2026 | El agente recuerda el caso, no a la persona. Así no hay que repetir los hechos y se guarda lo mínimo. Ya no quedan decisiones pendientes |
| 1.1 | 02/01/2027 | Se añade la identidad del agente: cuenta por función sin llaves, registro con instancia y versión, herramientas negadas por defecto (P8 a P10). Se define cuándo una tarea está terminada (sección 6, regla 8), para no dar nada por hecho sin evidencia |
