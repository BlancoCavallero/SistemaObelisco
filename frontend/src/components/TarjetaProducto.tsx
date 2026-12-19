import type { CSSProperties } from "react";
import type { Producto } from "../api";

/**
 * Ficha de un articulo del catalogo. La comparten /catalogo (que la anima al montar)
 * y la portada (que la revela al scrollear): el mismo markup, distinto disparador.
 */
export default function TarjetaProducto({
  producto,
  indice,
}: {
  producto: Producto;
  indice: number;
}) {
  const alt = `${producto.tipo} ${producto.color}, ${producto.medidas} cm`;
  return (
    <article className="tarjeta" style={{ "--i": indice } as CSSProperties}>
      <div className="retrato">
        {producto.imagen ? (
          <img src={producto.imagen} alt={alt} loading="lazy" decoding="async" />
        ) : (
          <span className="vacio" aria-hidden="true">
            sin foto
          </span>
        )}
      </div>
      <div className="datos">
        <h3>{producto.nombre}</h3>
        <p className="medidas">{producto.medidas} cm</p>
        <span className="disponibles">
          {producto.stock} disponible{producto.stock === 1 ? "" : "s"}
        </span>
      </div>
    </article>
  );
}
