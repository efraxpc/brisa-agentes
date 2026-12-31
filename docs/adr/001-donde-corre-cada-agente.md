# ADR 001: cada agente elige entre Cloud Run y Agent Runtime

- **Estado:** Propuesto
- **Fecha:** 31/12/2026
- **Decide:** Efrain

## Contexto

Hoy hay un solo agente, en Cloud Run. Recibe una pregunta, responde y termina.

El proyecto puede crecer con agentes distintos. Por ejemplo, uno que siga un reclamo durante días y tenga que recordar en qué va. Hay que saber dónde corre cada uno sin volver a discutirlo cada vez.

**Restricciones:** todo en Terraform, sin claves guardadas, en la región del ADR 002 y con poco gasto.

## Opciones

| | A. Todos en Cloud Run | B. Todos en Agent Runtime | C. Cada uno según lo que necesita |
|---|---|---|---|
| Agente que responde y termina | Encaja bien | Funciona, pero sobra | Cloud Run |
| Conversación con sesión | Se conecta aparte | Integrada | Agent Runtime |
| Tarea de horas o días | Hasta 60 minutos por pedido | Hasta 7 días, con pausas | Agent Runtime |
| Pantalla y piezas que no son agentes | Sí | No | Cloud Run |
| Claude sin clave guardada | Ya funciona | Sin probar | Hay que probarlo |
| Lo que hay que mantener | Un servicio | Dos: la pantalla sigue en Cloud Run | Dos servicios |

El precio no decide. Para 50 usuarios se calculó de 1 a 6 dólares al mes en Cloud Run y de 4 a 6 en Agent Runtime. El modelo cuesta mucho más que cualquiera de los dos.

## Decisión

**Opción C.** Cada agente elige en su `plan.md`:

- **Cloud Run** si responde y termina, si necesita control del contenedor o si no es un agente.
- **Agent Runtime** si mantiene una conversación o hace una tarea larga con pausas.

El agente de derechos **se queda en Cloud Run**.

**Por qué:** <mark>PENDIENTE: el motivo de Efrain</mark>

## Consecuencias

**Se gana**
- Cada agente corre donde encaja mejor.
- El agente que ya funciona no se toca.

**Se paga**
- Dos formas de publicar, dar permisos y vigilar.
- Los agentes en servicios distintos no comparten la sesión. Lo necesario viaja en el mensaje.

**Antes de publicar el primero en Agent Runtime**
- Probar que Claude funciona allí sin clave guardada.
- Medir tiempo y costo reales. Esta comparación sale de la documentación y de cálculos, no de una prueba propia.

## Cuándo revisarla

- Si mantener dos servicios cuesta más de lo que ayuda.
- Si Claude sin clave no funciona en Agent Runtime.
- Si pasan seis meses y ningún agente necesitó Agent Runtime.

## Relacionado

- `constitution.md`, punto 3, regla 6
- ADR 002, la región de la nube
