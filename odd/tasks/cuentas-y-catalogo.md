# Feature: cuentas y catálogo (roles, colores/categorías dinámicas, profundidad, seed)

Roles de usuario con enforcement, colores y categorías extensibles, medida opcional de
profundidad, y carga inicial de la base desde los catálogos del proveedor.

Estado: **cerrada** (2026-12-19). T1–T11 hechas, 354 tests verdes, ruff limpio y build del
frontend OK.

## Specs

Citas verbatim del pedido del usuario (2026-11-19) y de las respuestas a clarificaciones.

- **S1** — "quiero hacer una seccion de cuentas, el administrador,Jefe y empleado seran los
  roles primarios"
- **S2** — "el administrador tendra acceso a todo y solo habra uno"
- **S3** — "el jefe tendra acceso a todo excepto a las cuentas" → aclarado: **solo gestión de
  usuarios** queda fuera para el jefe; ve cuentas corrientes de clientes y todo lo demás.
- **S4** — "el empleado solo a cargar articulos, ventas y revisar stock" → aclarado: "necesito
  que el empleado pueda vender asi que debe poder acceder al precio y carrito de ventas".
  Pantallas empleado: Recepción (cargar artículos), Venta (precio y carrito), Depósito (stock).
  Sin conteo, precios (carga de listas), proveedores ni cuentas corrientes.
- **S5** — "necestiamos hacer que los colores y categorias se puedan agregar mas de ser
  necesario"
- **S6** — "en as medidas de los muebles debemos agregar profundida como opcional"
- **S7** — "debemos cargar la base con datos, por ejemplo utilizaremos los catalogos que
  tenemos en documentos para hacerlo" → catálogos en `docs/catalogos/` (no versionados, ver
  `.gitignore`; 121 MB): "Catálogo MASSA MUEBLES Linea Paraiso.pdf" (19 págs), "FIR 24 -
  CATÁLOGO EXTERIOR 2026.pdf" (15 págs), "WhatsApp Image 2026-11-18 at 4.11.31 PM.jpeg".
- **S8** — nombre de la sección: "Usuarios (/usuarios)" — `/cuentas` sigue siendo cuentas
  corrientes de clientes.

Requisito del MVP modificado: mvp.md item 8 decía "dos roles como máximo"; pasa a tres roles
(S1). Consecuencia: se actualiza la doc de diseño.

Notas de diseño derivadas (propuesta, validar en implementación):
- "Solo habrá uno" (S2): se enforcea un único administrador activo; para reemplazarlo, el admin
  actual promueve a otro usuario y su propio rol cambia automáticamente (transferencia), o se
  desactiva la cuenta. Nunca puede quedar el sistema sin administrador activo.
- Color pasa de choices fijos a modelo `Color` (nombre único, activo) con la misma semilla de
  15 colores actuales; `Producto.color` pasa a FK. El nombre visible se deriva del modelo.
- Profundidad: `profundidad_cm` nullable en `Producto`; la cadena de medidas queda
  `alto x ancho x largo [x profundidad]`.

## Tasks

| ID | Specs | Ruta | Descripción | Commit |
|----|-------|------|-------------|--------|
| T1 | S1-S4 | inline | Rol JEFE en modelo + migración, helpers `puede_administrar`/`puede_gestionar_usuarios`/`puede_operar` | 6e446d8 |
| T2 | S1-S4, S8 | inline | API de usuarios CRUD bajo `/api/usuarios/` (solo admin): listar, crear, editar rol/nombre, activar/desactivar, resetear contraseña; reglas de admin único | 8912c93 |
| T3 | S1-S4, S8 | inline | Página Usuarios en frontend (`/usuarios`, solo admin visible en menú) | c3739ac |
| T4 | S1-S4 | inline | Enforcement por rol en backend: permisos DRF por endpoint (empleado: recepción/venta/depósito; jefe: todo menos usuarios) | 83883c3 |
| T5 | S1-S4 | inline | Frontend: ocultar/bloquear rutas según rol, menú por rol, perfil con rol | c3739ac |
| T6 | S5 | inline | Modelo `Color` + migración de datos desde COLORES, `Producto.color` a FK, endpoint GET/POST `/api/colores/` (admin/jefe crean), tests | b23d5b8 |
| T7 | S5 | inline | UI: alta de color y categoría/tipo en línea desde Recepción y sección de gestión | c5de48f |
| T8 | S6 | inline | `profundidad_cm` opcional: modelo, migración, serializers, cadena de medidas, formularios frontend, tests | b23d5b8 |
| T9 | S7 | inline | Extracción de datos de `docs/catalogos/` (PDFs + imagen de WhatsApp con OCR/visión) a dataset estructurado | e55d3c2 |
| T10 | S7 | inline | Management command `cargar_catalogo` idempotente: categorías/tipos/colores/productos/precios de lista desde el dataset; corrido en dev | a972681 |
| T11 | S1-S7 | inline | Docs: actualizar `docs/relevamiento/mvp.md` (item 8, 3 roles), diseño y pendientes; cerrar feature | a6bdf44 |

## Log

- **L1** (2026-11-19) — Pedido original verbatim: "quiero hacer una seccion de cuentas, el
  administrador,Jefe y empleado seran los roles primarios, el administrador tendra acceso a
  todo y solo habra uno, el jefe tendra acceso a todo excepto a las cuentas y el empleado solo
  a cargar articulos, ventas y revisar stock. Ademas necestiamos hacer que los colores y
  categorias se puedan agregar mas de ser necesario y tambien. en as medidas de los muebles
  debemos agregar profundida como opcional, y debemos cargar la base con datos, por ejemplo
  utilizaremos los catalogos que tenemos en documentos para hacerlo"
- **L2** (2026-11-19) — Hallazgo: `/cuentas` ya existe como cuentas corrientes de clientes
  (saldos/pagos/morosos). Decisión del usuario: la sección nueva se llama "Usuarios
  (/usuarios)".
- **L3** (2026-11-19) — Decisión del usuario: "las cuentas" fuera del alcance del jefe = solo
  la gestión de usuarios. El jefe sí ve cuentas corrientes de clientes.
- **L4** (2026-11-19) — Decisión del usuario: "necesito que el empleado pueda vender asi que
  debe poder acceder al precio y carrito de ventas".
- **L5** (2026-11-19) — Catálogos: el usuario los dejó en `CatDoc/` dentro del repo.
- **L6** (2026-12-19) — Catálogos: "actualmente los catalogos en formato pdf estan en catDoc,
  tu puedes guardarlos donde te parezca correcto". Decisión: se mueven a `docs/catalogos/`, que
  ya estaba en `.gitignore` (121 MB contra el guard de CI de 5 MB y el límite de 100 MB de
  GitHub). Quedan en el árbol de trabajo, fuera de git. El alcance del negocio está validado:
  "el alcance del negocio ya esta validado" → R8 deja de estar bloqueada.
- **L7** (2026-12-19) — T2 commiteada (`8912c93`) con la suite verde (277) y ruff limpio. Lint
  de paso: `70a7fc9` arregla dos hallazgos de ruff que venían de T1.

**Slice 1 cerrado en `626d42e`** (T1, T2, más el `ci:` que quedaba de R15): 5 commits,
526 líneas contra `origin/main`, pasado el límite de ~400. Antes de seguir se registra el
corte: el próximo slice arranca en T3 y no lleva más cambios de backend de usuarios.
- **L8** (2026-12-19) — T4 commiteada (`83883c3`), 328 tests verdes. Dos decisiones de
  interpretación que no son permiso de endpoint y quedan en la vista: (a) vender en cuenta
  corriente es del admin o del jefe → el empleado recibe 403 (S4: vende, pero las cuentas
  corrientes quedan fuera de su alcance, igual que la pantalla de Cuentas); (b) crear
  categoría, tipo o color desde Recepción lo puede hacer cualquiera que opere, porque T7 pide
  alta en línea desde Recepción y S5 pide que agregar un rubro no sea un bloqueo (si no, el
  empleado que recibe una línea nueva tendría que inventar un rubro existente).

**Slice 2 cerrado en `83883c3`** (T4). Próximo slice: T3 + T5 (frontend de usuarios y por rol).
- **L9** (2026-12-19) — T3 + T5 commiteadas (`c3739ac`): `frontend/src/roles.ts` decide menú y guard
  con los mismos tres permisos que el backend, la barra de staff pasa a ser un componente
  compartido y `/usuarios` existe solo para el admin. Verificado con `npm run build` (tsc +
  vite); no hay runner de tests de frontend en el repo.

**Slice 3 cerrado en `c3739ac`** (T3 + T5): 1.624 líneas sobre `origin/main` en 8 commits. La
publicación sigue siendo decisión del usuario y, por tamaño, va como PR encadenado por slices
(S1 roles+usuarios, S2 permisos, S3 frontend, S4 colores+profundidad). Próximo slice: T6 + T8.
- **L10** (2026-12-19) — T6 + T8 commiteadas (`b23d5b8`), 347 tests verdes. `Color` es modelo
  (semilla de 15 en la migración `0003`, `Producto.color` FK), `POST /api/colores/` recibe
  `etiqueta` y deriva el nombre con slugify, y `GET /api/colores/` mantiene la forma
  `{valor, etiqueta}`. `profundidad_cm` (migración `0004`) es nullable y va como cuarto número
  de `medidas`; la restricción única lleva una variante parcial para los productos sin
  profundidad porque en SQL dos NULL son distintos. La FK obligó a ampliar la superficie de
  edición a `inventario/views.py` (la búsqueda del conteo consultaba `color__icontains`) y a
  `core/management/commands/seed_demo.py`. `6738474` suma `profundidad_cm` a la búsqueda de
  duplicados que usa Recepción.
- **L11** (2026-12-19) — T9 commiteada (`e55d3c2`): dataset de 2 categorías, 14 tipos,
  15 colores y 32 productos. Ningún catálogo trae color ni precio, 14 de 32 no tienen las tres
  medidas, y la imagen de WhatsApp son lustres de madera (no colores del sistema). Todo hueco
  queda anotado en `notas` y en `catalogo/datos/README.md`; no se inventó ningún dato.
- **L12** (2026-12-19) — Decisión del usuario para T10, ante los 32 productos sin color y los
  14 sin medidas: **color marcador "Sin especificar" + cargar solo los 18 con medidas
  completas**; los 14 incompletos quedan documentados hasta que se midan en el local. No se
  afloja el modelo.

**Slice 4 cerrado en `e55d3c2`** (T6 + T8 + T9, más `6738474`): próximo slice T7 + T10.
- **L13** (2026-12-19) — T7 commiteada (`c5de48f`), verificado con `npm run build`. Alcance de
  "sección de gestión": se resuelve con el alta en línea desde Recepción (S5 pide poder agregar
  colores y categorías cuando hacen falta). Renombrar, desactivar u ordenar colores y categorías
  no tiene endpoint ni pedido: queda como mejora futura, junto con el mensaje de duplicado en
  inglés que hoy da DRF para categoría y tipo (colores sí responde en español).
- **L14** (2026-12-19) — T10 commiteada (`a972681`): `cargar_catalogo` con `--archivo` y
  `--dry-run`. Corrida real en dev: la primera pasada creó 1 categoría, 14 tipos, 1 color
  (`sin-especificar`) y 18 productos; la segunda creó 0. La base de dev queda con 33 productos
  (15 del seed demo + 18 del catálogo) y 16 colores.
- **L15** (2026-12-19) — Cierre: T1–T11 hechas. Verificación final: 354 tests verdes, ruff
  limpio, `makemigrations --check` sin cambios, `manage.py check` OK, `npm run build` OK.
  Queda sin publicar: la rama `develop` va 16 commits adelante de `origin/main` (3.589 líneas),
  y el push/PR/merge es decisión del usuario; por tamaño va como PR encadenado por slices.

## Pendientes que deja esta feature (fuera de su alcance)

- Renombrar/desactivar colores y categorías (hoy solo se crean).
- Mensaje de duplicado en inglés de DRF para categoría y tipo.
- Los 14 productos del catálogo sin medidas completas: se cargan cuando se midan en el local.
- Del MVP siguen abiertas R4/R19 (devoluciones y cambios), R16 (documento para el contador,
  espera Q4), R24 (subida de imágenes), R26 (baja lógica desde la app), R27 (devolución a
  proveedor), R14 (medir el tiempo de carga), R12 (localidad como entidad) y R7 (roadmap);
  Q3 (consignación) sigue sin responder.

## Review nativo (RDD)

- **L16** (2026-12-19) — `assess` con `baseRef=d01f4fa` da `nativeRisk: high` / `reviewDue: true`,
  pero el único motivo es `.github/workflows/release.yml` (12 líneas de `4cc6c4f`, del feature
  anterior: publicar la URL de producción en el release); el resto del candidato no dispara
  riesgo alto. `review.start` (3 lentes: risk, reliability, readability) fue rechazado en
  preflight con `lens_context_budget_exceeded`: el candidato (63 archivos, 3.627 líneas, 17
  commits) no entra en el presupuesto de contexto de los revisores, así que no se creó
  autoridad de review. Decisión del usuario: **dejarlo así**; el review nativo queda registrado
  como no corrido y la publicación (push/PR/merge) queda a decisión del usuario. La
  verificación propia sigue en pie: 354 tests, ruff limpio, `makemigrations --check` sin
  cambios, `manage.py check` OK y `npm run build` OK.
- **L17** (2026-12-19) — El CI del PR #19 (Postgres) falló en un solo test: el historial
  de costos de un producto inexistente daba 500 (`Producto.objects.get(pk)` sin atrapar) y
  el test de permisos asumía `pk=1`, que en Postgres no existe porque las secuencias no se
  reinician entre tests. Corregido en `da9e568`: `get_object_or_404` en
  `HistorialPreciosView`, la ruta del test armada con el pk real y dos casos nuevos (jefe lee
  el historial y producto inexistente da 404). Verificado en sqlite y en Postgres local: 356
  tests verdes en los dos; CI del PR en verde (test, frontend y docker).

**L18 — Restos de catálogo cerrados en `catalogo-gestion` (2026-12-19):** la edición y la baja
lógica de categorías, tipos y colores llegaron con su propia feature
(`odd/tasks/catalogo-gestion.md`): PATCH `/api/categorias/<id>/`, `/api/tipos/<id>/` y
`/api/colores/<slug>/` (todo el personal, baja lógica sin DELETE), listados `?todos=1` para la
gestión, duplicados en español, gestión dentro de Recepción y la regla de visibilidad (un
producto de algo desactivado se oculta solo si no tiene existencias). Queda cerrado el pendiente
"edición/desactivación de colores y categorías" y el "mensaje de duplicado en inglés para
categoría/tipo".
