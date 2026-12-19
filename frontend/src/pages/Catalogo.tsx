import { useEffect, useState } from "react";
import { api, type Catalogo } from "../api";
import TarjetaProducto from "../components/TarjetaProducto";

export default function CatalogoPagina() {
  const [catalogo, setCatalogo] = useState<Catalogo | null>(null);
  const [categoria, setCategoria] = useState<string | undefined>(undefined);
  const [error, setError] = useState<string | null>(null);
  const [cargando, setCargando] = useState(true);

  useEffect(() => {
    let vigente = true;
    setCargando(true);
    setError(null);

    api
      .catalogo(categoria)
      .then((datos: Catalogo) => {
        if (vigente) setCatalogo(datos);
      })
      .catch((causa: Error) => {
        if (vigente) setError(causa.message);
      })
      .finally(() => {
        if (vigente) setCargando(false);
      });

    return () => {
      vigente = false;
    };
  }, [categoria]);

  const productos = catalogo?.productos ?? [];
  const categorias = catalogo?.categorias ?? [];

  return (
    <div data-ambiente={categoria ?? ""} className="contenedor">
      <header className="cabecera">
        <h1>Lo que hay en el local</h1>
        <p>
          Muebles, electrodomésticos, blanquería y todo lo demás. Lo que ves es lo que está
          disponible hoy.
        </p>
      </header>

      {categorias.length > 0 && (
        <nav className="colecciones" aria-label="Categorías">
          <button
            className="chip"
            aria-pressed={categoria === undefined}
            onClick={() => setCategoria(undefined)}
          >
            Todo
          </button>
          {categorias.map((c) => (
            <button
              key={c.nombre}
              className="chip"
              aria-pressed={categoria === c.nombre}
              onClick={() => setCategoria(c.nombre)}
            >
              {c.nombre} <span aria-hidden="true">·</span> {c.total}
            </button>
          ))}
        </nav>
      )}

      <p aria-live="polite" className="estado" hidden={!cargando && !error}>
        {cargando ? "Cargando el catálogo…" : error}
      </p>

      <section className="grilla" aria-label="Artículos disponibles">
        {productos.map((producto, indice) => (
          <TarjetaProducto key={producto.id} producto={producto} indice={indice} />
        ))}
      </section>

      {!cargando && !error && productos.length === 0 && (
        <p className="estado">Todavía no hay artículos cargados en esta categoría.</p>
      )}
    </div>
  );
}
