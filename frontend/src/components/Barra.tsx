import type { Perfil } from "../api";
import LogoObelisco from "./LogoObelisco";
import { etiquetaRol, rutaActual, seccionParaRuta, seccionesDelMenu } from "../roles";

export default function Barra({ perfil, onSalir }: { perfil: Perfil; onSalir: () => void }) {
  const actual = seccionParaRuta(rutaActual())?.clave;

  return (
    <nav className="barra" aria-label="Secciones">
      <a className="barra-marca" href="/" aria-label="Obelisco, inicio">
        <LogoObelisco className="barra-logo" />
        <span className="barra-marca-nombre">Obelisco</span>
      </a>
      <span className="barra-sesion">
        <span className="barra-chip">
          {perfil.nombre} · {etiquetaRol(perfil)}
        </span>
        <button className="barra-salir" onClick={onSalir}>
          Salir
        </button>
      </span>
      {/* Despues de la sesion: en el DOM y en pantalla las secciones quedan abajo,
          asi el orden de tabulacion coincide con lo que se ve. */}
      <span className="barra-enlaces">
        {seccionesDelMenu(perfil).map((seccion) => (
          <a
            key={seccion.clave}
            href={seccion.ruta}
            className="barra-pildora"
            aria-current={seccion.clave === actual ? "page" : undefined}
          >
            {seccion.etiqueta}
          </a>
        ))}
      </span>
    </nav>
  );
}
