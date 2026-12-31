# ADR 002: la nube corre en us-central1 (Iowa), no en São Paulo

- **Estado:** Aceptado. Migración pendiente
- **Fecha:** 31/12/2026
- **Decide:** Efrain

## Contexto

La primera versión se publicó en São Paulo (`southamerica-east1`). Es un proyecto de estudio, con poco uso y sin datos reales de personas. Importa más gastar poco que responder unas décimas de segundo antes.

## Opciones

| | São Paulo | us-central1 (Iowa) | Otras de Estados Unidos con precio Tier 1, como us-east1 |
|---|---|---|---|
| Cloud Run, por pedido | 1,4 veces el precio base | Precio base | Precio base |
| Uso gratis de Cloud Run | Se descuenta a precio base, así que rinde menos | Rinde completo | Rinde completo |
| GPU en Cloud Run | No | Sí | Depende de la región |
| Distancia desde Brasil | Cerca | Lejos | Lejos |

No hay una sola región más barata: varias comparten el precio más bajo de Cloud Run.

## Decisión

Usar **us-central1** para todo.

**Por qué:** está entre las más baratas, su uso gratis rinde completo y tiene GPU en Cloud Run si algún día hace falta.

## Consecuencias

**Se gana**
- Menor precio por pedido.

**Se paga**
- Cada pedido viaja más lejos. El modelo tarda varios segundos, así que se notará poco, pero hay que medirlo.
- Los datos quedan en Estados Unidos. Con datos reales de personas habría que revisar la LGPD antes.
- Cambiar de región no es mover: Terraform borra 10 recursos y crea 10 nuevos, y cambia la dirección de la pantalla.

**Ahorro real:** hoy es casi cero, porque el uso es muy bajo. El modelo cuesta mucho más que la región.

## Cuándo revisarla

- Si se usan datos reales de personas.
- Si la demora molesta a quien usa el agente.

## Fuentes

- [Precios de Cloud Run](https://cloud.google.com/run/pricing)
- [Regiones de Cloud Run](https://docs.cloud.google.com/run/docs/locations)
