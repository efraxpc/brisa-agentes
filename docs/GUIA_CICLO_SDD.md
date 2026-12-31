# Guía: el ciclo completo de un agente con SDD

Tu agente de derechos del pasajero, del primer archivo a la nube y de vuelta al principio.

Une dos cosas: el [ciclo de vida de Agents CLI](https://google.github.io/agents-cli/guide/lifecycle/), de Google, y los archivos de SDD. Ese ciclo solo trae una spec; aquí agregamos constitución, plan y tareas.

Versión 2 · 31/12/2026 · Nuevo: los ADR, dónde van y qué partes tienen

## 1. El mapa

```
constitution → spec → plan → tasks
                       └ ADR, si la decisión es grande
      ↑                        ↓
  aprender                 construir + memoria
      ↑                        ↓
  observar  ←  publicar  ←  evaluar
```

| Fase de Google | Archivo de SDD | En tu proyecto | Hoy |
|---|---|---|---|
| 0. Spec | `constitution.md`, `spec.md` | carpeta principal y `specs/` | 🟡 faltan decisiones |
| 1. Scaffold (crear la base) | `plan.md` | carpetas y Terraform | ✅ hecho a mano |
| 2. Build (construir) | `tasks.md` | `agente/` | 🟡 falta `filtrar_por_data` |
| 2b. Memoria | decisiones en `spec.md` | `agente/memoria.py` | 🟡 solo en el experimento |
| 3. Orchestrate (varios agentes) | `plan.md` | un solo grafo | ⚪ no hace falta |
| 4. Evaluate (evaluar) | criterios de `spec.md` | `tests/` y `avaliacao/` | 🟡 faltan 9 respuestas ideales |
| 5. Deploy (publicar) | `plan.md` | Cloud Build, Terraform, Cloud Run | ✅ versión anterior publicada |
| 6. Publish (app de Gemini) | ninguno | no se usa | ⚪ opcional |
| 7. Observe (observar) | "Lo aprendido" en `spec.md` | Cloud Trace y BigQuery | ✅ rastros activos |

En Google la memoria va dentro de la fase 2. Aquí la separo porque es lo que vas a construir.

**No usamos los comandos `agents-cli`.** Tu proyecto ya tiene su propia base, y el evaluador de esa herramienta viene preparado para Gemini. Tú evalúas con Claude. Usamos el ciclo, no la herramienta.

## 2. Los archivos

```
passageiro-evals/
  constitution.md              una para todo el proyecto
  specs/
    000-agente/spec.md         qué es el agente completo
    001-filtrar-memorias/
      spec.md                  qué y por qué
      plan.md                  cómo
      tasks.md                 en qué orden
    002-.../                   la siguiente función
  docs/adr/
    001-....md                 una decisión grande y su porqué
```

Los ejemplos usan una función inventada, **responder también en inglés**, para no darte las respuestas de la 001. Las plantillas vacías están en `~/projetos/plantillas-sdd`.

### constitution.md

- **Responde:** ¿qué vale siempre?
- **Decides:** tú.
- **Contiene:** misión, principios, tecnologías, calidad, seguridad, forma de trabajo y cambios.
- **No va aquí:** detalles de una sola función.

```
P2. Cada derecho lleva su artículo, y sale de la regla recibida.
Por qué: el pasajero puede verificarlo.
Se comprueba con: problemas() en agente/agent.py
```

### specs/000-agente/spec.md

- **Responde:** ¿qué es este agente?
- **Decides:** tú.
- **Contiene:** herramientas, memoria, límites, éxito y dónde corre. Es la spec que propone Google.
- **No va aquí:** cómo se construye cada función.

```
## Herramientas
buscar_regra(tema): trae la regla vigente
## Límites
Nunca citar un artículo que no esté en la regla
## Éxito
90 % de los pedidos sigue el camino correcto
0 artículos inventados
```

### spec.md de una función

- **Responde:** ¿qué debe pasar y por qué?
- **Decides:** tú. La IA busca huecos.
- **Contiene:** para qué, decisiones, criterios, evaluación, qué queda fuera y lo aprendido.
- **No va aquí:** nombres de librerías ni código. Eso va en el plan.

```
## Para qué
Que un turista entienda sus derechos sin traductor.
## Decisiones
| Caso | Qué hacemos | Por qué |
| Pregunta en inglés | Responde en inglés | Es lo que entiende |
| Pregunta en francés | Responde en portugués | No podemos evaluar el francés |
## Criterios
1. Dada una pregunta en inglés, entonces la respuesta está en inglés
   y conserva "Art. 27".
2. Dada una pregunta fuera de tema en inglés, entonces el rechazo
   también está en inglés.
```

### plan.md

- **Responde:** ¿cómo lo hacemos?
- **Decides:** la IA propone y tú corriges.
- **Contiene:** archivos que cambian, revisión de la constitución, alternativa descartada, costo y cómo volver atrás.
- **No va aquí:** decisiones nuevas sobre qué debe pasar. Si aparece una, vuelve a la spec.

```
## Archivos que cambian
agente/esquema.py: Intencao gana el campo idioma    (criterio 1)
agente/agent.py:   ESCREVER usa ese idioma          (criterio 1)
agente/agent.py:   los avisos fijos están solo en
                   portugués; hay que traducirlos   (criterio 2)
## Alternativa descartada
Un agente para cada idioma: dos cosas que mantener.
```

El tercer punto es la razón de hacer un plan: nadie lo habría visto leyendo solo la spec.

### tasks.md

- **Responde:** ¿en qué orden?
- **Decides:** la IA propone y tú corriges.
- **Contiene:** pasos pequeños, cada uno unido a un criterio.
- **No va aquí:** tareas vagas como "mejorar el agente".

```
- [ ] T1. Prueba: pregunta en inglés, verla fallar    (criterio 1)
- [ ] T2. Campo idioma en esquema.py                  (criterio 1)
- [ ] T3. Avisos fijos en dos idiomas                 (criterio 2)
- [ ] T4. Dos preguntas nuevas en la evaluación
- [ ] T5. Pasan las pruebas viejas y las nuevas
```

### docs/adr/: decisiones grandes (NUEVO en la versión 2)

ADR significa *Architecture Decision Record*: una página corta que guarda una decisión importante y su porqué.

- **Responde:** ¿por qué elegimos esto y no lo otro?
- **Decides:** tú o el equipo. La IA puede comparar opciones.
- **No va aquí:** decisiones pequeñas o fáciles de deshacer. Esas quedan en el plan.

**¿Va antes o después de SDD?** Ni antes ni después: acompaña al ciclo. Se escribe cuando aparece una decisión grande.

| Momento | Ejemplo | Qué pasa después |
|---|---|---|
| Al hacer la constitución (paso 1) | Usar ADK y Google Cloud | La regla queda en la constitución |
| **Al hacer el plan (paso 4), lo más común** | Este agente va en Agent Runtime | El plan enlaza el ADR |
| Después de observar (paso 10) | Cuesta demasiado, hay que cambiar | Un ADR nuevo reemplaza al anterior |

**Cuándo escribir uno:** si cambia la estructura del sistema, afecta seguridad, costo o calidad, o es difícil de deshacer.

**Sus partes:**

| Parte | Qué dice |
|---|---|
| Título y número | La decisión en pocas palabras |
| Estado y fecha | Propuesto, aceptado o reemplazado |
| Contexto | El problema y las restricciones |
| Opciones | Qué se comparó |
| Decisión | Qué se eligió y por qué |
| Consecuencias | Qué se gana y qué se paga |

Un ADR aceptado no se edita. Si cambias de idea, escribes otro y los enlazas. En la constitución es al revés: siempre muestra la regla vigente.

Por ahora basta con saber qué es y dónde va. Lo profundizamos cuando llegue la primera decisión grande.

## 3. Prepara Ubuntu

El entorno del proyecto es de Windows. En Ubuntu usa uno aparte, para no dañarlo. Corre esto cada vez que abras la terminal:

```
cd ~/projetos/passageiro-evals
export UV_PROJECT_ENVIRONMENT=~/.venvs/passageiro
```

## 4. Paso a paso: primera vuelta, función 001

### Paso 1. Cerrar la constitución
- **Archivo:** `constitution.md`
- **Haz:** decide los tres `PENDIENTE`, cada uno con su porqué.
- **Pasas si:** no queda ningún `PENDIENTE`.

### Paso 2. Describir el agente
- **Archivo:** `specs/000-agente/spec.md`
- **Haz:** copia `spec-agente.md` de las plantillas y complétalo mirando el `README.md`.

```
mkdir -p specs/000-agente
cp ~/projetos/plantillas-sdd/spec-agente.md specs/000-agente/spec.md
```

- **Pasas si:** cabe en una pantalla y el éxito tiene números.

### Paso 3. Aclarar la spec 001
- **Archivo:** `specs/001-filtrar-memorias/spec.md` (ya escrita)
- **Pide:**

```
Lee constitution.md y specs/001-filtrar-memorias/spec.md.
Hazme máximo 3 preguntas sobre casos que la spec no decide.
No escribas código ni cambies archivos.
```

- **Haz:** decide y agrega tus respuestas a la tabla. Agrega también "Cómo se evalúa".
- **Pasas si:** la IA ya no tendría que adivinar nada importante.

### Paso 4. Plan
- **Archivo:** `specs/001-filtrar-memorias/plan.md`
- **Pide:**

```
Lee la constitución y la spec 001. Escribe plan.md con el formato de
~/projetos/plantillas-sdd/plan.md. No escribas código.
```

- **Haz:** busca piezas que nadie pidió y quítalas.
- **ADR:** si el plan toma una decisión grande, escríbela en `docs/adr/` y enlázala. En la 001 no debería hacer falta.
- **Pasas si:** entiendes cada línea y respeta la constitución.

### Paso 5. Tareas
- **Archivo:** `specs/001-filtrar-memorias/tasks.md`
- **Haz:** pide las tareas con la plantilla y compáralas con la spec.
- **Pasas si:** cada criterio tiene una tarea y cada tarea sirve para algo.

### Paso 6. Construir la memoria
- **Archivo:** `agente/memoria.py`
- **Haz:** escribe `filtrar_por_data`. Las pruebas ya existen y hoy fallan, que es lo correcto.

```
uv run pytest -q tests/exercicio_memoria.py
```

- **Pasas si:** pasan las 5 pruebas.

### Paso 7. Evaluar
Hay dos preguntas distintas: ¿el código está bien? y ¿el agente responde bien?

```
uv run pytest -q
uv run python -m avaliacao.piramide 2 --max 5
uv run python -m avaliacao.piramide 3
uv run python -m avaliacao.experimento_memoria --vezes 2
```

El último comando compara el agente sin memoria, con memoria vencida y con tu filtro. Usan tu suscripción de Claude en este PC.

- **Pasas si:** el agente con tu filtro aprueba tanto como el agente sin memoria.
- **Si falla:** no toques el código todavía. Mira la tabla de la sección 5.

### Paso 8. Publicar
- **Haz:** guarda los cambios en git, crea la imagen y pide el plan de Terraform. Los comandos completos están en `README.md`, sección "Nuvem".
- **Cuidado:** crear la imagen corre las evaluaciones en la nube y gasta créditos de la API de Claude. El plan también mostrará el arreglo de métricas que quedó pendiente.
- **Pasas si:** leíste el plan, lo aprobaste y el agente responde en Cloud Run.

En esta vuelta las respuestas publicadas **no cambian**, porque el agente en la nube todavía no usa memoria. Practicas el camino completo con poco riesgo.

### Paso 9. Observar
- **Haz:** pregunta algo al agente publicado y abre su rastro en [Cloud Trace](https://console.cloud.google.com/traces/explorer?project=practica-518901).
- **Mira:** qué pasos recorrió, cuánto tardó cada uno y si hubo correcciones.
- **Pasas si:** puedes contar qué hizo el agente sin leer el código.

### Paso 10. Aprender y repetir
- **Archivo:** "Lo aprendido", en la spec 001
- **Haz:** anota qué pasó. Si una respuesta salió mal, conviértela en una pregunta de evaluación.
- **Pasas si:** ya sabes cuál es la siguiente spec.

## 5. Cuando algo falla, ¿a dónde vuelvo?

| Qué pasó | Vuelve a |
|---|---|
| La spec no decía qué hacer | `spec.md`, y después el código |
| La spec es clara y el código no la cumple | el código |
| La solución es mala o muy cara | `plan.md` |
| El mismo problema aparece en varias funciones | `constitution.md` |
| La respuesta es buena y la evaluación la reprueba | la pregunta o la rúbrica |

## 6. Las tres vueltas

1. **001, filtrar memorias.** Aprendes el ciclo completo con una función pequeña.
2. **002, usar memoria en el agente publicado.** La memoria llega a la nube con tu filtro puesto. Los recuerdos hablan de reglas, no de personas. Aquí decides dónde se guardan y cuánto duran.
3. **003, la eliges tú con datos.** Sale de lo que viste en los rastros o de una respuesta mala. Así se cierra el ciclo.

La 002 y la 003 son propuestas. Pueden cambiar con lo que aprendas en la primera vuelta.

## 7. Lista para imprimir

- [ ] 1. Constitución sin pendientes
- [ ] 2. Spec del agente en una pantalla
- [ ] 3. Spec 001 aclarada
- [ ] 4. Plan leído y corregido, con un ADR si hay una decisión grande
- [ ] 5. Tareas unidas a criterios
- [ ] 6. Código con sus 5 pruebas en verde
- [ ] 7. Evaluación sin empeorar
- [ ] 8. Plan de Terraform aprobado y agente publicado
- [ ] 9. Un rastro leído y explicado
- [ ] 10. Lo aprendido escrito y siguiente spec elegida
