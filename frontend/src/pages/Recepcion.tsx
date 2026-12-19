import { useEffect, useMemo, useState } from "react";
import {
  api,
  type Categoria,
  type ColorGestion,
  type Perfil,
  type Producto,
  type Tipo,
} from "../api";
import Barra from "../components/Barra";

type Entrada = "entrada_compra" | "entrada_inventario_inicial";

type Alta = "categoria" | "tipo" | "color";

type Clase = "categoria" | "tipo" | "color";

// Fila del catalogo en edicion: la clave es el id o, en colores, el slug del valor.
type Renombre = { clase: Clase; clave: string; valor: string };

function AltaEnLinea({
  etiqueta,
  valor,
  ocupado,
  onCambiar,
  onCrear,
  onCancelar,
}: {
  etiqueta: string;
  valor: string;
  ocupado: boolean;
  onCambiar: (valor: string) => void;
  onCrear: () => void;
  onCancelar: () => void;
}) {
  return (
    <div className="alta-linea">
      <label>
        {etiqueta}
        <input
          value={valor}
          autoFocus
          onChange={(e) => onCambiar(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter") {
              e.preventDefault();
              onCrear();
            }
          }}
        />
      </label>
      <div className="acciones">
        <button
          className="secundario"
          type="button"
          onClick={onCrear}
          disabled={ocupado || !valor.trim()}
        >
          {ocupado ? "Agregando…" : "Agregar"}
        </button>
        <button className="link-fino" type="button" onClick={onCancelar}>
          Cancelar
        </button>
      </div>
    </div>
  );
}

// Mismo patron que el alta en linea, pero para renombrar una fila ya existente.
function RenombreEnLinea({
  etiqueta,
  valor,
  ocupado,
  onCambiar,
  onGuardar,
  onCancelar,
}: {
  etiqueta: string;
  valor: string;
  ocupado: boolean;
  onCambiar: (valor: string) => void;
  onGuardar: () => void;
  onCancelar: () => void;
}) {
  return (
    <div className="alta-linea">
      <label>
        {etiqueta}
        <input
          value={valor}
          autoFocus
          onChange={(e) => onCambiar(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter") {
              e.preventDefault();
              onGuardar();
            }
          }}
        />
      </label>
      <div className="acciones">
        <button
          className="secundario"
          type="button"
          onClick={onGuardar}
          disabled={ocupado || !valor.trim()}
        >
          {ocupado ? "Guardando…" : "Guardar"}
        </button>
        <button className="link-fino" type="button" onClick={onCancelar}>
          Cancelar
        </button>
      </div>
    </div>
  );
}

function FilaGestion({
  nombre,
  activo,
  ocupado,
  editando,
  valorEdicion,
  etiquetaEdicion,
  onCambiarEdicion,
  onEmpezar,
  onGuardar,
  onCancelar,
  onAlternar,
}: {
  nombre: string;
  activo: boolean;
  ocupado: boolean;
  editando: boolean;
  valorEdicion: string;
  etiquetaEdicion: string;
  onCambiarEdicion: (valor: string) => void;
  onEmpezar: () => void;
  onGuardar: () => void;
  onCancelar: () => void;
  onAlternar: () => void;
}) {
  return (
    <li className={activo ? "gestion-fila" : "gestion-fila inactivo"}>
      {editando ? (
        <RenombreEnLinea
          etiqueta={etiquetaEdicion}
          valor={valorEdicion}
          ocupado={ocupado}
          onCambiar={onCambiarEdicion}
          onGuardar={onGuardar}
          onCancelar={onCancelar}
        />
      ) : (
        <>
          <span className="gestion-nombre">{nombre}</span>
          <div className="acciones">
            <button
              className="link-fino"
              type="button"
              onClick={onEmpezar}
              disabled={ocupado}
              aria-label={`Renombrar ${nombre}`}
            >
              Renombrar
            </button>
            <button
              className="link-fino"
              type="button"
              onClick={onAlternar}
              disabled={ocupado}
              aria-label={`${activo ? "Desactivar" : "Activar"} ${nombre}`}
            >
              {activo ? "Desactivar" : "Activar"}
            </button>
          </div>
        </>
      )}
    </li>
  );
}

export default function Recepcion({ perfil, onSalir }: { perfil: Perfil; onSalir: () => void }) {
  // Las tres listas traen tambien los inactivos: los selectores filtran por activo
  // y el bloque de gestion los muestra atenuados para poder reactivarlos.
  const [categorias, setCategorias] = useState<Categoria[]>([]);
  const [tipos, setTipos] = useState<Tipo[]>([]);
  const [colores, setColores] = useState<ColorGestion[]>([]);

  const [categoria, setCategoria] = useState<number | "">("");
  const [tipo, setTipo] = useState<number | "">("");
  const [color, setColor] = useState("");
  const [medidas, setMedidas] = useState({
    alto_cm: "",
    ancho_cm: "",
    largo_cm: "",
    profundidad_cm: "",
  });

  const [alta, setAlta] = useState<Alta | null>(null);
  const [nuevoNombre, setNuevoNombre] = useState("");
  const [renombre, setRenombre] = useState<Renombre | null>(null);

  const [parecidos, setParecidos] = useState<Producto[] | null>(null);
  const [elegido, setElegido] = useState<Producto | null>(null);
  const [cantidad, setCantidad] = useState("1");
  const [entrada, setEntrada] = useState<Entrada>("entrada_compra");

  const [mensaje, setMensaje] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [ocupado, setOcupado] = useState(false);

  const categoriasActivas = useMemo(() => categorias.filter((c) => c.activo), [categorias]);
  const tiposDeCategoria = useMemo(
    () => tipos.filter((t) => t.activo && t.categoria === categoria),
    [tipos, categoria],
  );
  const coloresActivos = useMemo(() => colores.filter((c) => c.activo), [colores]);

  async function recargarCatalogo() {
    const [cats, tips, cols] = await Promise.all([
      api.categoriasTodas().catch(() => null),
      api.tiposTodos().catch(() => null),
      api.coloresTodos().catch(() => null),
    ]);
    if (cats) setCategorias(cats);
    if (tips) setTipos(tips);
    if (cols) setColores(cols);
  }

  useEffect(() => {
    recargarCatalogo();
  }, []);

  useEffect(() => {
    setTipo("");
    // Un tipo nuevo pertenece a la categoria anterior: si cambia, se cierra el alta.
    setAlta((actual) => (actual === "tipo" ? null : actual));
  }, [categoria]);

  const completo = useMemo(
    () => tipo !== "" && color !== "" && medidas.alto_cm && medidas.ancho_cm && medidas.largo_cm,
    [tipo, color, medidas],
  );

  function abrirAlta(cual: Alta) {
    if (cual === "tipo" && categoria === "") {
      setMensaje(null);
      setError("Elegí la categoría antes de agregar un tipo nuevo.");
      return;
    }
    setError(null);
    setMensaje(null);
    setNuevoNombre("");
    setAlta(cual);
    setRenombre(null);
  }

  function cerrarAlta() {
    setAlta(null);
    setNuevoNombre("");
  }

  async function crearEnLinea() {
    const nombre = nuevoNombre.trim();
    if (!nombre || alta === null) return;
    if (alta === "tipo" && categoria === "") {
      setError("Elegí la categoría antes de agregar un tipo nuevo.");
      return;
    }

    setOcupado(true);
    setError(null);
    setMensaje(null);
    try {
      if (alta === "categoria") {
        const nueva = await api.crearCategoria(nombre);
        await recargarCatalogo();
        setCategoria(nueva.id);
        setMensaje(`Se agregó la categoría "${nueva.nombre}".`);
      } else if (alta === "tipo") {
        const nuevo = await api.crearTipo(categoria as number, nombre);
        await recargarCatalogo();
        setTipo(nuevo.id);
        setMensaje(`Se agregó el tipo "${nuevo.nombre}".`);
      } else {
        const nuevo = await api.crearColor(nombre);
        await recargarCatalogo();
        setColor(nuevo.valor);
        setMensaje(`Se agregó el color "${nuevo.etiqueta}".`);
      }
      setAlta(null);
      setNuevoNombre("");
    } catch (causa) {
      setError((causa as Error).message);
    } finally {
      setOcupado(false);
    }
  }

  function empezarRenombre(clase: Clase, clave: string, valor: string) {
    setError(null);
    setMensaje(null);
    setAlta(null);
    setNuevoNombre("");
    setRenombre({ clase, clave, valor });
  }

  function cambiarValorRenombre(valor: string) {
    setRenombre((actual) => (actual ? { ...actual, valor } : actual));
  }

  async function guardarRenombre() {
    if (!renombre) return;
    const nombre = renombre.valor.trim();
    if (!nombre) return;

    setOcupado(true);
    setError(null);
    setMensaje(null);
    try {
      if (renombre.clase === "categoria") {
        const id = Number(renombre.clave);
        const actualizada = await api.editarCategoria(id, { nombre });
        setRenombre(null);
        // Renombrar cambia el codigo visible de sus productos: los tipos elegidos
        // dejan de ofrecerse hasta volver a elegirlos.
        if (categoria === id) setTipo("");
        await recargarCatalogo();
        setMensaje(`La categoría quedó como ${actualizada.nombre}.`);
      } else if (renombre.clase === "tipo") {
        const actualizado = await api.editarTipo(Number(renombre.clave), { nombre });
        setRenombre(null);
        await recargarCatalogo();
        setMensaje(`El tipo quedó como ${actualizado.nombre}.`);
      } else {
        const anterior = renombre.clave;
        const actualizado = await api.editarColor(anterior, { etiqueta: nombre });
        setRenombre(null);
        // Renombrar un color recalcula su slug: si estaba elegido, seguir el valor nuevo.
        if (color === anterior) setColor(actualizado.valor);
        await recargarCatalogo();
        setMensaje(`El color quedó como ${actualizado.etiqueta}.`);
      }
    } catch (causa) {
      setError((causa as Error).message);
    } finally {
      setOcupado(false);
    }
  }

  async function alternarActivo(clase: Clase, clave: string, activo: boolean) {
    setOcupado(true);
    setError(null);
    setMensaje(null);
    try {
      if (clase === "categoria") {
        const id = Number(clave);
        const actualizada = await api.editarCategoria(id, { activo: !activo });
        // Si se desactiva la categoria elegida, se limpia la seleccion y sus tipos.
        if (!actualizada.activo && categoria === id) {
          setCategoria("");
          setTipo("");
        }
        await recargarCatalogo();
        setMensaje(
          actualizada.activo
            ? `${actualizada.nombre} quedó activa.`
            : `${actualizada.nombre} quedó inactiva.`,
        );
      } else if (clase === "tipo") {
        const id = Number(clave);
        const actualizado = await api.editarTipo(id, { activo: !activo });
        if (!actualizado.activo && tipo === id) setTipo("");
        await recargarCatalogo();
        setMensaje(
          actualizado.activo
            ? `El tipo ${actualizado.nombre} quedó activo.`
            : `El tipo ${actualizado.nombre} quedó inactivo.`,
        );
      } else {
        const actualizado = await api.editarColor(clave, { activo: !activo });
        if (!actualizado.activo && color === clave) setColor("");
        await recargarCatalogo();
        setMensaje(
          actualizado.activo
            ? `El color ${actualizado.etiqueta} quedó activo.`
            : `El color ${actualizado.etiqueta} quedó inactivo.`,
        );
      }
    } catch (causa) {
      setError((causa as Error).message);
    } finally {
      setOcupado(false);
    }
  }

  function nombreDeCategoria(id: number): string {
    return categorias.find((c) => c.id === id)?.nombre ?? "—";
  }

  async function buscar() {
    setOcupado(true);
    setError(null);
    setMensaje(null);
    setElegido(null);
    try {
      const filtros: Record<string, string | number> = {
        tipo: tipo as number,
        color,
        alto_cm: Number(medidas.alto_cm),
        ancho_cm: Number(medidas.ancho_cm),
        largo_cm: Number(medidas.largo_cm),
      };
      // La profundidad es opcional: sin valor no filtra, para seguir encontrando
      // articulos cargados antes de que existiera el campo.
      if (medidas.profundidad_cm) filtros.profundidad_cm = Number(medidas.profundidad_cm);
      const encontrados = await api.buscar(filtros);
      setParecidos(encontrados);
      if (encontrados.length === 1) setElegido(encontrados[0]);
    } catch (causa) {
      setError((causa as Error).message);
    } finally {
      setOcupado(false);
    }
  }

  async function registrar() {
    setOcupado(true);
    setError(null);
    setMensaje(null);

    try {
      let producto = elegido;
      if (!producto) {
        producto = await api.crearProducto({
          tipo,
          color,
          alto_cm: Number(medidas.alto_cm),
          ancho_cm: Number(medidas.ancho_cm),
          largo_cm: Number(medidas.largo_cm),
          ...(medidas.profundidad_cm
            ? { profundidad_cm: Number(medidas.profundidad_cm) }
            : {}),
          modelo: "",
        });
      }

      await api.movimiento({ producto: producto.id, cantidad: Number(cantidad), tipo: entrada });
      setMensaje(`Entraron ${cantidad}. ${producto.nombre} quedó actualizado.`);
      setParecidos(null);
      setElegido(null);
      setCantidad("1");
    } catch (causa) {
      setError((causa as Error).message);
    } finally {
      setOcupado(false);
    }
  }

  return (
    <div className="contenedor estrecho">
      <Barra perfil={perfil} onSalir={onSalir} />

      <header className="cabecera">
        <h1>¿Qué llegó?</h1>
        <p>Buscá primero: si el artículo ya existe, se suma cantidad en lugar de crear otro.</p>
      </header>

      <section className="formulario" aria-label="Datos del artículo">
        <div className="campo">
          <label>
            Categoría
            <select value={categoria} onChange={(e) => setCategoria(e.target.value ? Number(e.target.value) : "")}>
              <option value="">Elegí…</option>
              {categoriasActivas.map((c) => (
                <option key={c.id} value={c.id}>{c.nombre}</option>
              ))}
            </select>
          </label>
          {alta === "categoria" ? (
            <AltaEnLinea
              etiqueta="Nueva categoría"
              valor={nuevoNombre}
              ocupado={ocupado}
              onCambiar={setNuevoNombre}
              onCrear={crearEnLinea}
              onCancelar={cerrarAlta}
            />
          ) : (
            <button className="link-fino" type="button" onClick={() => abrirAlta("categoria")}>
              Agregar nueva categoría…
            </button>
          )}
        </div>

        <div className="campo">
          <label>
            Tipo de artículo
            <select value={tipo} onChange={(e) => setTipo(e.target.value ? Number(e.target.value) : "")} disabled={!tiposDeCategoria.length}>
              <option value="">{tiposDeCategoria.length ? "Elegí…" : "Primero la categoría"}</option>
              {tiposDeCategoria.map((t) => (
                <option key={t.id} value={t.id}>{t.nombre}</option>
              ))}
            </select>
          </label>
          {alta === "tipo" ? (
            <AltaEnLinea
              etiqueta="Nuevo tipo de artículo"
              valor={nuevoNombre}
              ocupado={ocupado}
              onCambiar={setNuevoNombre}
              onCrear={crearEnLinea}
              onCancelar={cerrarAlta}
            />
          ) : (
            <button className="link-fino" type="button" onClick={() => abrirAlta("tipo")}>
              Agregar nuevo tipo…
            </button>
          )}
        </div>

        <div className="campo">
          <label>
            Color
            <select value={color} onChange={(e) => setColor(e.target.value)}>
              <option value="">Elegí…</option>
              {coloresActivos.map((c) => (
                <option key={c.valor} value={c.valor}>{c.etiqueta}</option>
              ))}
            </select>
          </label>
          {alta === "color" ? (
            <AltaEnLinea
              etiqueta="Nuevo color"
              valor={nuevoNombre}
              ocupado={ocupado}
              onCambiar={setNuevoNombre}
              onCrear={crearEnLinea}
              onCancelar={cerrarAlta}
            />
          ) : (
            <button className="link-fino" type="button" onClick={() => abrirAlta("color")}>
              Agregar nuevo color…
            </button>
          )}
        </div>

        <fieldset className="medidas">
          <legend>Medidas en cm</legend>
          {([
            ["alto_cm", "Alto"],
            ["ancho_cm", "Ancho"],
            ["largo_cm", "Largo"],
            ["profundidad_cm", "Profundidad (opcional)"],
          ] as const).map(([campo, etiqueta]) => (
            <label key={campo}>
              {etiqueta}
              <input
                type="number"
                inputMode="numeric"
                min={1}
                value={medidas[campo]}
                onChange={(e) => setMedidas({ ...medidas, [campo]: e.target.value })}
              />
            </label>
          ))}
        </fieldset>

        <button className="secundario" type="button" onClick={buscar} disabled={!completo || ocupado}>
          Buscar
        </button>
      </section>

      <details className="gestion-catalogo">
        <summary>Gestionar catálogo</summary>

        <section className="gestion-grupo" aria-label="Categorías">
          <h2 className="titulo-seccion">Categorías</h2>
          <p className="gestion-nota">
            Renombrar cambia el prefijo del código visible de sus productos (por ejemplo
            MUE-0012).
          </p>
          {categorias.length === 0 ? (
            <p className="gestion-nota">Todavía no hay categorías cargadas.</p>
          ) : (
            <ul className="gestion-filas">
              {categorias.map((c) => (
                <FilaGestion
                  key={c.id}
                  nombre={c.nombre}
                  activo={c.activo}
                  ocupado={ocupado}
                  editando={renombre?.clase === "categoria" && renombre.clave === String(c.id)}
                  valorEdicion={renombre?.clase === "categoria" ? renombre.valor : ""}
                  etiquetaEdicion="Nuevo nombre de la categoría"
                  onCambiarEdicion={cambiarValorRenombre}
                  onEmpezar={() => empezarRenombre("categoria", String(c.id), c.nombre)}
                  onGuardar={guardarRenombre}
                  onCancelar={() => setRenombre(null)}
                  onAlternar={() => alternarActivo("categoria", String(c.id), c.activo)}
                />
              ))}
            </ul>
          )}
        </section>

        <section className="gestion-grupo" aria-label="Tipos">
          <h2 className="titulo-seccion">Tipos</h2>
          {tipos.length === 0 ? (
            <p className="gestion-nota">Todavía no hay tipos cargados.</p>
          ) : (
            <ul className="gestion-filas">
              {tipos.map((t) => {
                const nombre = `${nombreDeCategoria(t.categoria)} / ${t.nombre}`;
                return (
                  <FilaGestion
                    key={t.id}
                    nombre={nombre}
                    activo={t.activo}
                    ocupado={ocupado}
                    editando={renombre?.clase === "tipo" && renombre.clave === String(t.id)}
                    valorEdicion={renombre?.clase === "tipo" ? renombre.valor : ""}
                    etiquetaEdicion="Nuevo nombre del tipo"
                    onCambiarEdicion={cambiarValorRenombre}
                    onEmpezar={() => empezarRenombre("tipo", String(t.id), t.nombre)}
                    onGuardar={guardarRenombre}
                    onCancelar={() => setRenombre(null)}
                    onAlternar={() => alternarActivo("tipo", String(t.id), t.activo)}
                  />
                );
              })}
            </ul>
          )}
        </section>

        <section className="gestion-grupo" aria-label="Colores">
          <h2 className="titulo-seccion">Colores</h2>
          {colores.length === 0 ? (
            <p className="gestion-nota">Todavía no hay colores cargados.</p>
          ) : (
            <ul className="gestion-filas">
              {colores.map((c) => (
                <FilaGestion
                  key={c.valor}
                  nombre={c.etiqueta}
                  activo={c.activo}
                  ocupado={ocupado}
                  editando={renombre?.clase === "color" && renombre.clave === c.valor}
                  valorEdicion={renombre?.clase === "color" ? renombre.valor : ""}
                  etiquetaEdicion="Nuevo nombre del color"
                  onCambiarEdicion={cambiarValorRenombre}
                  onEmpezar={() => empezarRenombre("color", c.valor, c.etiqueta)}
                  onGuardar={guardarRenombre}
                  onCancelar={() => setRenombre(null)}
                  onAlternar={() => alternarActivo("color", c.valor, c.activo)}
                />
              ))}
            </ul>
          )}
        </section>
      </details>

      {parecidos !== null && (
        <section className="resultado" aria-live="polite">
          {parecidos.length > 0 ? (
            <>
              <h2>{parecidos.length === 1 ? "Ya existe" : "Parecidos"}</h2>
              <ul className="lista">
                {parecidos.map((p) => (
                  <li key={p.id}>
                    <button
                      type="button"
                      className={elegido?.id === p.id ? "opcion activa" : "opcion"}
                      onClick={() => setElegido(p)}
                    >
                      <strong>{p.nombre}</strong>
                      <span>{p.id_visible}</span>
                    </button>
                  </li>
                ))}
              </ul>
            </>
          ) : (
            <p>No existe todavía. Se va a crear uno nuevo.</p>
          )}
        </section>
      )}

      {parecidos !== null && (
        <section className="formulario" aria-label="Registrar la entrada">
          <label>
            Cantidad
            <input
              type="number"
              inputMode="numeric"
              min={1}
              value={cantidad}
              onChange={(e) => setCantidad(e.target.value)}
            />
          </label>
          <label>
            ¿De dónde viene?
            <select value={entrada} onChange={(e) => setEntrada(e.target.value as Entrada)}>
              <option value="entrada_compra">Compra a un proveedor</option>
              <option value="entrada_inventario_inicial">Mercadería que ya estaba</option>
            </select>
          </label>
          <button className="principal" type="button" onClick={registrar} disabled={ocupado || !cantidad}>
            {ocupado ? "Registrando…" : elegido ? "Sumar a este artículo" : "Crear y registrar"}
          </button>
        </section>
      )}

      {mensaje && <p className="exito" role="status">{mensaje}</p>}
      {error && <p className="error" role="alert">{error}</p>}
    </div>
  );
}
