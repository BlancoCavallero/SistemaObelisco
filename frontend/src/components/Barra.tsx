import type { Perfil } from "../api";
import { etiquetaRol, rutaActual, seccionParaRuta, seccionesDelMenu } from "../roles";

export default function Barra({ perfil, onSalir }: { perfil: Perfil; onSalir: () => void }) {
  const actual = seccionParaRuta(rutaActual())?.clave;

  return (
    <nav className="barra" aria-label="Secciones">
      <span className="barra-enlaces">
        {seccionesDelMenu(perfil).map((seccion) => (
          <a
            key={seccion.clave}
            href={seccion.ruta}
            className="link-fino"
            aria-current={seccion.clave === actual ? "page" : undefined}
          >
            {seccion.etiqueta}
          </a>
        ))}
      </span>
      <span className="barra-sesion">
        <span>
          {perfil.nombre} · {etiquetaRol(perfil)}
        </span>
        <button className="link-fino" onClick={onSalir}>
          Salir
        </button>
      </span>
    </nav>
  );
}
