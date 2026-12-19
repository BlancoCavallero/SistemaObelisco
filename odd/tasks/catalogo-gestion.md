# Feature: gestión de categorías, tipos y colores desde Recepción

Cerrar los restos de `cuentas-y-catalogo`: renombrar y activar/desactivar categorías, tipos y
colores sin salir de Recepción (todo el personal), mensajes de duplicado en español y una regla
clara de visibilidad cuando se desactiva algo que todavía tiene productos.

## Specs

Citas verbatim del pedido del usuario (2026-12-19).

- **S1** — "editar y desactivar color/categoría" (los restos de `cuentas-y-catalogo`: "hoy solo
  se crean desde Recepción") → aclarado: **"Dentro de Recepción (todo el personal)"**: "Sin
  sección nueva: en Recepción, junto al alta en línea, botones para renombrar y desactivar
  categoría/tipo/color, disponibles para empleado, jefe y admin."
- **S2** — "mensaje de duplicado en español para categoría/tipo"
- **S3** — "se ocultan solo si no hay existencias en el deposito" (respuesta a qué pasa con los
  productos que ya usan un color, tipo o categoría desactivados)
- **S4** — "Sí, con aviso en la UI" (¿se permite renombrar una categoría?) — "la UI advierte que
  cambia el prefijo del código visible. Si existe un margen por categoría en Parametro se copia
  también al nombre nuevo."

Notas de diseño derivadas:
- Desactivar un color, tipo o categoría no toca los productos: solo lo saca de los selectores de
  alta. Los productos que lo usan se ocultan de la búsqueda de Recepción (y del catálogo público,
  que ya exige stock > 0) **únicamente si su stock es 0**; con existencias siguen visibles y
  vendibles. Reactivar es el mismo PATCH con `activo: true`.
- `GET /api/colores/`, `/api/categorias/` y `/api/tipos/` sin parámetros siguen siendo los
  selectores (solo activos, misma forma que hoy). Con `?todos=1` listan también los inactivos
  para la gestión.
- Editar un color recalcula su slug (`nombre`) desde la etiqueta, igual que el alta; los
  productos apuntan a la FK, así que conservan el color y su nombre derivado se actualiza.
- Renombrar una categoría migra la clave del margen vigente en `Parametro` agregando una fila
  con fecha de hoy (o actualizando la de hoy si ya existe): el pasado no se reescribe.
- No se expone DELETE: la baja es siempre lógica (`activo: false`).

## Tasks

| ID | Specs | Ruta | Descripción | Commit |
|----|-------|------|-------------|--------|
| T1 | S1, S2 | inline | Backend: `TipoProducto.activo` + migración; serializers con `activo`, duplicados en español y rechazo de inactivos al crear producto; PATCH de categorías/tipos/colores y listados `?todos=1` | 90fdbeb |
| T2 | S3 | inline | Backend: búsqueda oculta productos con color/tipo/categoría inactivos y stock 0; migración del margen al renombrar categoría | 90fdbeb |
| T3 | S1, S4 | inline | Frontend: bloque "Gestionar catálogo" en Recepción (renombrar, activar/desactivar categorías, tipos y colores), aviso al renombrar categoría, selects sincronizados | 79e28e1 |
| T4 | S1-S4 | inline | Tests, verificación (pytest, ruff, build), docs y cierre | este commit |

## Log

- **L1** (2026-12-19) — Pedido verbatim: "continua y levanta de nuevo el dev". Ante la pregunta
  de con qué seguir, el usuario eligió "Colores y categorías: edición y baja" ("Cerrar los restos
  de cuentas-y-catalogo: editar y desactivar color/categoría (hoy solo se crean desde Recepción)
  y mensaje de duplicado en español para categoría/tipo"). Decisiones: gestión dentro de
  Recepción para todo el personal; los productos de algo desactivado se ocultan solo si no hay
  existencias en el depósito; renombrar categoría se permite con aviso en la UI y copiando el
  margen por categoría si existe.

- **L2** (2026-12-19) — Implementada y verificada. Backend (T1+T2, `90fdbeb`, con los 27 tests
  nuevos de `tests/test_catalogo_gestion.py` escritos antes en RED: 24 fallaban) y frontend (T3,
  `79e28e1`), delegados a dos workers con superficies disjuntas. Evidencia: `406 passed` (suite
  completa), `ruff check . --no-cache` limpio, `makemigrations --check` sin pendientes,
  `npm run build` OK, migración `0005` aplicada a la DB de dev y smoke en vivo contra
  `localhost:5173` (`/api/colores/?todos=1`, `/api/categorias/?todos=1`, `/api/tipos/?todos=1` y
  catálogo público con 33 productos). Decisiones de implementación: `?todos=1` como interruptor
  de gestión (los selectores sin params no cambian de forma); el tipo también entra en la
  gestión (S1) con `activo` propio; el catálogo público no se toca porque ya exige stock > 0;
  al renombrar un color se recalcula el slug y los productos lo siguen por FK; la migración del
  margen usa `update_or_create` sobre la fila de hoy (`clave="margen"`) para no reescribir el
  pasado.

- **L3** (2026-12-19) — Review nativo (`review-70a02a6e1dfba298`, lentes `risk` y `reliability`): el
  refuter marcó 2 hallazgos CRITICAL (`R1-001`, `R3-001`, el mismo agujero): `validate_tipo` solo
  rechazaba el tipo inactivo y no su categoría, así que desactivar una categoría dejaba sus tipos
  activos y `POST /api/productos/` respondía 201 con un producto bajo una categoría retirada (que
  además la búsqueda nueva ocultaba al instante por tener stock 0). Corregido en
  `catalogo/serializers.py` (`validate_tipo` mira también `tipo.categoria.activo` → 400
  `{"tipo": ["La categoría de ese tipo está desactivada."]}`) con test nuevo en RED primero
  (`test_no_se_puede_crear_producto_con_categoria_inactiva`); 26 líneas de diff, 407 tests verdes,
  ruff limpio. La captura del plan de corrección (`correction_plan_required`,
  `request_hash=sha256:9ea20e05…`) fue rechazada por la herramienta como `stale for current
  STATUS` en tres intentos, aunque el STATUS reofrecía el mismo slot (misma revisión
  `sha256:4f89ac9a…`): **el review queda en `correction_required`, sin aprobación de este
  candidato**; la corrección se commiteó aparte por la política ordinaria del repo.

- **L4** (2026-12-19) — Segundo review nativo del candidato corregido
  (`review-75ae3f756aba724b`, target `sha256:c1964acb…`, lentes `risk` y `reliability`): el
  refuter marcó 1 CRITICAL (`R1-001`): `Parametro.renombrar_categoria` colisionaba con la clave
  reservada `default` del margen si una categoría se renombraba a "default" (el dict-comprehension
  dejaba que el orden del dict decidiera si se pisaba el margen global o el override migrado), y
  la validación de categoría no lo impedía. Corregido: `CategoriaSerializer.validate_nombre`
  rechaza `default` (case-insensitive) → 400 `{"nombre": ["Ese nombre está reservado."]}`; y
  `renombrar_categoria` arma el dict explícito (descarta la clave vieja y mueve el valor de la
  categoría renombrada, sin tocar `default`). 4 tests nuevos en RED primero; 88 líneas de diff; 411
  tests verdes; ruff limpio. La captura del plan de corrección volvió a ser rechazada como `stale
  for current STATUS` (mismo muro del review anterior, en forma objeto y cadena), así que este
  lineage también queda en `correction_required`, sin aprobación, y la corrección se commiteó por
  la política ordinaria.

- **L5** (2026-12-19) — Tercer review nativo (`review-9db95dfc2eae01b8`, target
  `sha256:c5a79635…`): 2 CRITICAL (`R1-001`, `R3-001`, mismo agujero): `renombrar_categoria`
  guardaba renombrar **a** `default` pero no renombrar una categoría preexistente que ya se
  llamaba `default` (nombre que la línea base permitía): su clave vieja se confundía con el piso
  global y el renombre borraba `default` del diccionario de margen, cambiando el margen de todas
  las categorías sin override. Corregido: el guard también excluye `viejo == "default"`, así que
  renombrar esa categoría no toca `Parametro`. 1 test nuevo en RED primero; 31 líneas de diff;
  412 tests verdes; ruff limpio. La captura del plan de corrección volvió a rechazarse como
  `stale for current STATUS` (tercer lineage consecutivo con el mismo muro); el lineage queda en
  `correction_required`, sin aprobación, y la corrección se commiteó por la política ordinaria.

- **L6** (2026-12-19) — Cuarto review nativo (`review-f7bfcb7861fbc98b`, target
  `sha256:cf034b07…`): 1 CRITICAL inferencial (`R1-001`): la migración del margen al renombrar
  hacía read-modify-write sin lock — dos renombres concurrentes el mismo día podían pisarse la
  clave migrada (el que perdía caía al margen global y cambiaba su precio). Corregido:
  `renombrar_categoria` corre en `transaction.atomic()`, bloquea las filas de `Parametro`
  (`clave="margen"`) con `select_for_update()` **antes** de leer el valor vigente y escribe
  desde esa lectura fresca. 1 test nuevo en RED primero (espía el orden lock → read);
  75 líneas de diff; 413 tests verdes; ruff limpio. La captura del plan de corrección volvió a
  rechazarse como `stale for current STATUS`; el lineage queda en `correction_required`, sin
  aprobación, y la corrección se commiteó por la política ordinaria.
