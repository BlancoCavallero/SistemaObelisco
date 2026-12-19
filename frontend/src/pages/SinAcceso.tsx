import type { Perfil } from "../api";
import Barra from "../components/Barra";
import { etiquetaRol, rutaDeEntrada, seccionParaRuta } from "../roles";

export default function SinAcceso({
  perfil,
  onSalir,
  aviso,
}: {
  perfil: Perfil;
  onSalir: () => void;
  aviso?: string | null;
}) {
  const entrada = rutaDeEntrada(perfil);
  const destino = seccionParaRuta(entrada);

  return (
    <div className="contenedor estrecho">
      <Barra perfil={perfil} onSalir={onSalir} />

      <header className="cabecera">
        <h1>Sin acceso</h1>
        <p>
          Tu sesión es <strong>{perfil.nombre} · {etiquetaRol(perfil)}</strong> y esta sección no
          está a tu alcance.
        </p>
      </header>

      {aviso && (
        <p className="exito" role="status">
          {aviso}
        </p>
      )}

      <p>
        <a className="link-fino" href={entrada}>
          Ir a {destino?.etiqueta ?? "tu sección"}
        </a>
      </p>
    </div>
  );
}
