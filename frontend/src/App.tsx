import { useEffect, useState, type ComponentType } from "react";
import { api, type Perfil } from "./api";
import CatalogoPagina from "./pages/Catalogo";
import Login from "./pages/Login";
import Conteo from "./pages/Conteo";
import Cuentas from "./pages/Cuentas";
import Deposito from "./pages/Deposito";
import Inicio from "./pages/Inicio";
import Precios from "./pages/Precios";
import Producto from "./pages/Producto";
import Proveedores from "./pages/Proveedores";
import Recepcion from "./pages/Recepcion";
import SinAcceso from "./pages/SinAcceso";
import Usuarios from "./pages/Usuarios";
import Venta from "./pages/Venta";
import { puedeAbrir, rutaActual, seccionParaRuta, type ClaveSeccion } from "./roles";

type PaginaProps = {
  perfil: Perfil;
  onSalir: () => void;
  onRefrescarPerfil: (aviso?: string) => void | Promise<void>;
};

// La tabla de secciones de roles.ts decide el menu y el guard; aca solo se mapea
// cada seccion a su pagina.
const PAGINAS: Record<ClaveSeccion, ComponentType<PaginaProps>> = {
  recepcion: Recepcion,
  venta: Venta,
  deposito: Deposito,
  conteo: Conteo,
  precios: Precios,
  proveedores: Proveedores,
  cuentas: Cuentas,
  usuarios: Usuarios,
  producto: Producto,
};

export default function App() {
  const [ruta, setRuta] = useState(rutaActual);
  const [perfil, setPerfil] = useState<Perfil | null>(null);
  const [verificando, setVerificando] = useState(true);
  const [aviso, setAviso] = useState<string | null>(null);

  useEffect(() => {
    const alCambiar = () => setRuta(rutaActual());
    window.addEventListener("popstate", alCambiar);
    return () => window.removeEventListener("popstate", alCambiar);
  }, []);

  useEffect(() => {
    api.me()
      .then(setPerfil)
      .catch(() => setPerfil(null))
      .finally(() => setVerificando(false));
  }, []);

  async function salir() {
    await api.logout().catch(() => undefined);
    setPerfil(null);
    setAviso(null);
  }

  async function refrescarPerfil(avisoNuevo?: string) {
    setAviso(avisoNuevo ?? null);
    try {
      setPerfil(await api.me());
    } catch {
      setPerfil(null);
    }
  }

  if (ruta.startsWith("/catalogo")) {
    return (
      <main>
        <CatalogoPagina />
        <p className="contenedor" style={{ paddingBottom: "2rem" }}>
          <a className="link-fino" href="/">Volver al inicio</a>
        </p>
      </main>
    );
  }

  const seccion = seccionParaRuta(ruta);
  if (seccion) {
    if (verificando) return <p className="contenedor estrecho estado">Verificando sesión…</p>;
    if (!perfil) {
      return (
        <Login
          onEntrar={(entrante) => {
            setAviso(null);
            setPerfil(entrante);
          }}
        />
      );
    }
    if (!puedeAbrir(perfil, seccion)) {
      return <SinAcceso perfil={perfil} onSalir={salir} aviso={aviso} />;
    }
    const Pagina = PAGINAS[seccion.clave];
    return <Pagina perfil={perfil} onSalir={salir} onRefrescarPerfil={refrescarPerfil} />;
  }

  return <Inicio />;
}
