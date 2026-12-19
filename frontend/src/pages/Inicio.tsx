import { useEffect, useRef, useState } from "react";
import { api, type Catalogo } from "../api";
import LogoObelisco from "../components/LogoObelisco";
import TarjetaProducto from "../components/TarjetaProducto";

/**
 * Portada publica en dos actos: la marca ocupa la primera pantalla y, debajo, el
 * catalogo completo aparece al scrollear. El revelado lo arma el observer; si el
 * navegador no lo tiene, el catalogo queda visible desde el primer render.
 */
export default function Inicio() {
  const [catalogo, setCatalogo] = useState<Catalogo | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [cargando, setCargando] = useState(true);

  // "armado" se decide en el primer render (no en un efecto) para que las tarjetas
  // no parpadeen visibles antes de esconderse; "revelado" lo enciende el observer.
  const [armado] = useState(() => typeof IntersectionObserver !== "undefined");
  const [revelado, setRevelado] = useState(false);
  const [pistaVisible, setPistaVisible] = useState(true);
  const seccionRef = useRef<HTMLElement | null>(null);

  useEffect(() => {
    let vigente = true;
    setCargando(true);
    setError(null);

    api
      .catalogo()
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
  }, []);

  // Observer creado una sola vez: el revelado no se rearma en cada render.
  useEffect(() => {
    const nodo = seccionRef.current;
    if (!nodo || typeof IntersectionObserver === "undefined") return;

    const observador = new IntersectionObserver(
      (entradas) => {
        if (entradas.some((entrada) => entrada.isIntersecting)) {
          setRevelado(true);
          observador.disconnect();
        }
      },
      // Un poco antes del borde inferior: la seccion ya se ve cuando arranca.
      { rootMargin: "0px 0px -10% 0px" },
    );
    observador.observe(nodo);

    return () => observador.disconnect();
  }, []);

  // La pista de scroll se despide apenas el usuario se mueve.
  useEffect(() => {
    const alScrollear = () => setPistaVisible(window.scrollY < 24);
    alScrollear();
    window.addEventListener("scroll", alScrollear, { passive: true });
    return () => window.removeEventListener("scroll", alScrollear);
  }, []);

  const productos = catalogo?.productos ?? [];
  const clasesSeccion = [
    "contenedor",
    "portada-catalogo",
    armado ? "armado" : "",
    revelado ? "revelado" : "",
  ]
    .filter(Boolean)
    .join(" ");

  return (
    <main className="portada">
      <header className="portada-header">
        <a className="portada-marca" href="/" aria-label="Obelisco, inicio">
          <LogoObelisco className="portada-logo" />
          <span className="portada-marca-nombre">Obelisco</span>
        </a>
        <nav className="portada-acceso" aria-label="Acceso">
          <a className="boton-sesion" href="/recepcion">
            Iniciar sesión
          </a>
        </nav>
      </header>

      <div className="portada-hero">
        <div className="inicio-marca">
          <LogoObelisco className="obelisco" />
          <h1 className="inicio-nombre">Obelisco</h1>
          <p className="inicio-bajada">
            Muebles, electrodomésticos, blanquería y todo para la casa.
          </p>
          <p className="inicio-lugar">Tres Lomas · Provincia de Buenos Aires</p>
        </div>

        <p className={`portada-pista${pistaVisible ? "" : " oculta"}`} aria-hidden="true">
          <span>Deslizá</span>
          <span className="portada-chevron" />
        </p>
      </div>

      <section ref={seccionRef} className={clasesSeccion} aria-label="Catálogo completo">
        <header className="cabecera">
          <h2>Lo que hay en el local</h2>
          <p>
            Muebles, electrodomésticos, blanquería y todo lo demás. Lo que ves es lo que está
            disponible hoy.
          </p>
        </header>

        <p aria-live="polite" className="estado" hidden={!cargando && !error}>
          {cargando ? "Cargando el catálogo…" : error}
        </p>

        <section className="grilla" aria-label="Artículos disponibles">
          {productos.map((producto, indice) => (
            <TarjetaProducto key={producto.id} producto={producto} indice={indice} />
          ))}
        </section>

        {!cargando && !error && productos.length === 0 && (
          <p className="estado">Todavía no hay artículos cargados en el local.</p>
        )}
      </section>
    </main>
  );
}
