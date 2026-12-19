# Feature: cuentas y catálogo (roles, colores/categorías dinámicas, profundidad, seed)

Roles de usuario con enforcement, colores y categorías extensibles, medida opcional de
profundidad, y carga inicial de la base desde los catálogos del proveedor.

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
| T2 | S1-S4, S8 | inline | API de usuarios CRUD bajo `/api/usuarios/` (solo admin): listar, crear, editar rol/nombre, activar/desactivar, resetear contraseña; reglas de admin único | |
| T3 | S1-S4, S8 | inline | Página Usuarios en frontend (`/usuarios`, solo admin visible en menú) | |
| T4 | S1-S4 | inline | Enforcement por rol en backend: permisos DRF por endpoint (empleado: recepción/venta/depósito; jefe: todo menos usuarios) | |
| T5 | S1-S4 | inline | Frontend: ocultar/bloquear rutas según rol, menú por rol, perfil con rol | |
| T6 | S5 | inline | Modelo `Color` + migración de datos desde COLORES, `Producto.color` a FK, endpoint GET/POST `/api/colores/` (admin/jefe crean), tests | |
| T7 | S5 | inline | UI: alta de color y categoría/tipo en línea desde Recepción y sección de gestión | |
| T8 | S6 | inline | `profundidad_cm` opcional: modelo, migración, serializers, cadena de medidas, formularios frontend, tests | |
| T9 | S7 | inline | Extracción de datos de `docs/catalogos/` (PDFs + imagen de WhatsApp con OCR/visión) a dataset estructurado | |
| T10 | S7 | inline | Management command `cargar_catalogo` idempotente: categorías/tipos/colores/productos/precios de lista desde el dataset; corrido en dev | |
| T11 | S1-S7 | inline | Docs: actualizar `docs/relevamiento/mvp.md` (item 8, 3 roles), diseño y pendientes; cerrar feature | |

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
