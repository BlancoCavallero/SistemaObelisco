# Feature: portada que muestra el catálogo al scrollear y botones modernizados

Rediseño de la portada pública de Obelisco: al scrollear aparece el catálogo completo, el
acceso de personal pasa a "Iniciar sesión" en el header y se modernizan los botones sin
salir de la paleta actual.

## Specs

Citas verbatim del pedido del usuario (2026-12-19).

- **S1** — "sin perder el estilo que tenemos actualmente, modernicemos un poco el front"
- **S2** — "quiero que escroleando la pantalla principal del obelizco con una trancision
  vistoza a la vez que fluida se vea el catalogo completo de muebles"
- **S3** — "el boton de catalogo desaparecera"
- **S4** — "el boton de personal pasara a ser de iniciar secion y estara en el header a la
  derecha"
- **S5** — "luego manteniendo la paleta de colores modernizaremos un poco los demas botones"
- **S6** — "tomo como ejemplo el front del proyecto intellops"

Notas de diseño derivadas:
- La portada (`/`) queda en dos actos: el hero de marca (pantalla completa, centrado, igual
  que hoy) y debajo la sección del catálogo completo (todos los disponibles de `/api/catalogo/`,
  en la grilla de tarjetas que ya existe). El revelado usa transform y opacity (nunca layout),
  con IntersectionObserver y transiciones del sistema (`--curva`, `--entrada`), y se apaga con
  `prefers-reduced-motion`.
- `Iniciar sesión` en el header (derecha) lleva a `/recepcion`, que muestra el Login si no hay
  sesión, igual que hoy.
- `/catalogo` sigue existiendo como enlace profundo (con sus chips por categoría); la portada
  muestra el catálogo completo, sin filtros.
- La paleta (`tokens.css`) no cambia: tinta, papel, tenue, linea, ambiente y radios. La
  referencia de modernización son los botones del front de intellops (borde + radio, hover de
  acento, secundario transparente), traducidos a esta paleta clara.

## Tasks

| ID | Specs | Ruta | Descripción | Commit |
|----|-------|------|-------------|--------|
| T1 | S1-S4, S6 | inline | Portada: header con marca e "Iniciar sesión" a la derecha, hero sin botones, sección del catálogo completo revelada al scrollear (transición fluida + tarjetas escalonadas, reduced-motion respetado) | |
| T2 | S1, S5, S6 | inline | Botones modernizados manteniendo la paleta: principal, secundario, chips, opciones y enlaces de barra | |
| T3 | S1-S6 | inline | Verificación (`npm run build`, rutas existentes), docs y cierre | |

## Log

- **L1** (2026-12-19) — Pedido verbatim: "sin perder el estilo que tenemos actualmente,
  modernicemos un poco el front, quiero que escroleando la pantalla principal del obelizco con
  una trancision vistoza a la vez que fluida se vea el catalogo completo de muebles, el boton de
  catalogo desaparecera y el boton de personal pasara a ser de iniciar secion y estara en el
  header a la derecha, luego manteniendo la paleta de colores modernizaremos un poco los demas
  botones, tomo como ejemplo el front del proyecto intellops"
