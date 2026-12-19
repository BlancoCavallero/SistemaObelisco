import { useEffect, useState } from "react";
import { api, type Perfil, type Usuario } from "../api";
import Barra from "../components/Barra";
import { ROLES, etiquetaDeRol } from "../roles";

type Props = {
  perfil: Perfil;
  onSalir: () => void;
  onRefrescarPerfil: (aviso?: string) => void | Promise<void>;
};

const VACIO = { username: "", nombre: "", rol: "empleado", password: "" };

export default function Usuarios({ perfil, onSalir, onRefrescarPerfil }: Props) {
  const [usuarios, setUsuarios] = useState<Usuario[]>([]);
  const [nuevo, setNuevo] = useState(VACIO);
  const [editando, setEditando] = useState<number | null>(null);
  const [edicion, setEdicion] = useState({ nombre: "", rol: "empleado" });
  const [clave, setClave] = useState<{ id: number; valor: string } | null>(null);
  const [mensaje, setMensaje] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [ocupado, setOcupado] = useState(false);

  function refrescar() {
    api.usuarios().then(setUsuarios).catch(() => setUsuarios([]));
  }

  useEffect(() => {
    refrescar();
  }, []);

  async function crear(evento: React.FormEvent) {
    evento.preventDefault();
    setOcupado(true);
    setError(null);
    setMensaje(null);
    try {
      const creado = await api.crearUsuario({
        username: nuevo.username.trim(),
        password: nuevo.password,
        nombre: nuevo.nombre.trim(),
        rol: nuevo.rol,
      });
      setNuevo(VACIO);
      refrescar();
      if (creado.rol === "admin") {
        // Con un admin nuevo, el backend pasa la cuenta actual a jefatura: se avisa
        // y se refresca la sesion, que ya no puede estar en /usuarios.
        const aviso = `La administración pasó a ${creado.username}. Tu cuenta quedó como jefatura.`;
        setMensaje(aviso);
        await onRefrescarPerfil(aviso);
        return;
      }
      setMensaje(`Usuario ${creado.username} creado.`);
    } catch (causa) {
      setError((causa as Error).message);
    } finally {
      setOcupado(false);
    }
  }

  function empezarEdicion(usuario: Usuario) {
    setEditando(usuario.id);
    setEdicion({ nombre: usuario.nombre, rol: usuario.rol });
    setClave(null);
    setMensaje(null);
    setError(null);
  }

  async function guardarEdicion(usuario: Usuario) {
    setOcupado(true);
    setError(null);
    setMensaje(null);
    try {
      const cambios: { nombre?: string; rol?: string } = {};
      const nombre = edicion.nombre.trim();
      if (nombre !== usuario.nombre) cambios.nombre = nombre;
      if (edicion.rol !== usuario.rol) cambios.rol = edicion.rol;
      if (Object.keys(cambios).length === 0) {
        setEditando(null);
        setMensaje("No había cambios para guardar.");
        return;
      }

      const actualizado = await api.editarUsuario(usuario.id, cambios);
      setEditando(null);
      refrescar();

      if (actualizado.rol === "admin" && usuario.rol !== "admin") {
        const aviso = `La administración pasó a ${actualizado.username}. Tu cuenta quedó como jefatura.`;
        setMensaje(aviso);
        await onRefrescarPerfil(aviso);
        return;
      }
      if (usuario.id === perfil.id) await onRefrescarPerfil();
      setMensaje(`${actualizado.username} quedó actualizado.`);
    } catch (causa) {
      setError((causa as Error).message);
    } finally {
      setOcupado(false);
    }
  }

  async function alternarActivo(usuario: Usuario) {
    setOcupado(true);
    setError(null);
    setMensaje(null);
    try {
      const actualizado = await api.editarUsuario(usuario.id, { activo: !usuario.activo });
      refrescar();
      setMensaje(
        actualizado.activo
          ? `${actualizado.username} quedó activo.`
          : `${actualizado.username} quedó inactivo. El historial se conserva.`,
      );
    } catch (causa) {
      setError((causa as Error).message);
    } finally {
      setOcupado(false);
    }
  }

  async function guardarClave(usuario: Usuario) {
    if (!clave || !clave.valor.trim()) return;
    setOcupado(true);
    setError(null);
    setMensaje(null);
    try {
      await api.editarUsuario(usuario.id, { password: clave.valor });
      setClave(null);
      setMensaje(`Contraseña de ${usuario.username} actualizada.`);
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
        <h1>Usuarios</h1>
        <p>
          Quiénes entran al sistema y con qué rol. Hay un solo administrador: si pasás la
          administración a otro usuario, tu cuenta queda como jefatura.
        </p>
      </header>

      {mensaje && <p className="exito" role="status">{mensaje}</p>}
      {error && <p className="error" role="alert">{error}</p>}

      <h2 className="titulo-seccion">{usuarios.length} usuarios</h2>
      {usuarios.length === 0 ? (
        <p className="estado">Todavía no hay usuarios cargados.</p>
      ) : (
        <ul className="lista">
          {usuarios.map((usuario) => (
            <li key={usuario.id} className="linea-usuario">
              {editando === usuario.id ? (
                <div className="formulario" style={{ padding: 0 }}>
                  <label>
                    Nombre
                    <input
                      value={edicion.nombre}
                      onChange={(e) => setEdicion({ ...edicion, nombre: e.target.value })}
                    />
                  </label>
                  <label>
                    Rol
                    <select
                      value={edicion.rol}
                      onChange={(e) => setEdicion({ ...edicion, rol: e.target.value })}
                    >
                      {ROLES.map((rol) => (
                        <option key={rol.valor} value={rol.valor}>{rol.etiqueta}</option>
                      ))}
                    </select>
                  </label>
                  <div className="acciones">
                    <button
                      className="secundario"
                      type="button"
                      onClick={() => guardarEdicion(usuario)}
                      disabled={ocupado}
                    >
                      Guardar
                    </button>
                    <button className="link-fino" type="button" onClick={() => setEditando(null)}>
                      Cancelar
                    </button>
                  </div>
                </div>
              ) : (
                <>
                  <div>
                    <strong>{usuario.nombre || usuario.username}</strong>
                    <span>
                      {usuario.username} · {etiquetaDeRol(usuario.rol)} ·{" "}
                      {usuario.activo ? "activo" : "inactivo"}
                    </span>
                  </div>
                  <div className="acciones">
                    <button
                      className="link-fino"
                      type="button"
                      onClick={() => empezarEdicion(usuario)}
                      disabled={ocupado}
                    >
                      Editar
                    </button>
                    <button
                      className="link-fino"
                      type="button"
                      onClick={() => {
                        setClave({ id: usuario.id, valor: "" });
                        setEditando(null);
                      }}
                      disabled={ocupado}
                    >
                      Resetear contraseña
                    </button>
                    {usuario.rol !== "admin" && (
                      <button
                        className="link-fino"
                        type="button"
                        onClick={() => alternarActivo(usuario)}
                        disabled={ocupado}
                      >
                        {usuario.activo ? "Desactivar" : "Activar"}
                      </button>
                    )}
                  </div>
                </>
              )}

              {clave?.id === usuario.id && (
                <div className="formulario" style={{ padding: 0 }}>
                  <label>
                    Contraseña nueva para {usuario.username}
                    <input
                      type="password"
                      value={clave.valor}
                      onChange={(e) => setClave({ id: usuario.id, valor: e.target.value })}
                      autoComplete="new-password"
                    />
                  </label>
                  <div className="acciones">
                    <button
                      className="secundario"
                      type="button"
                      onClick={() => guardarClave(usuario)}
                      disabled={ocupado || !clave.valor.trim()}
                    >
                      Guardar contraseña
                    </button>
                    <button className="link-fino" type="button" onClick={() => setClave(null)}>
                      Cancelar
                    </button>
                  </div>
                </div>
              )}
            </li>
          ))}
        </ul>
      )}

      <section aria-label="Nuevo usuario">
        <h2 className="titulo-seccion">Agregar</h2>
        <form className="formulario" onSubmit={crear}>
          <label>
            Usuario
            <input
              value={nuevo.username}
              onChange={(e) => setNuevo({ ...nuevo, username: e.target.value })}
              autoComplete="off"
              autoCapitalize="none"
              required
            />
          </label>
          <label>
            Nombre
            <input
              value={nuevo.nombre}
              onChange={(e) => setNuevo({ ...nuevo, nombre: e.target.value })}
              autoComplete="off"
            />
          </label>
          <label>
            Rol
            <select value={nuevo.rol} onChange={(e) => setNuevo({ ...nuevo, rol: e.target.value })}>
              {ROLES.map((rol) => (
                <option key={rol.valor} value={rol.valor}>{rol.etiqueta}</option>
              ))}
            </select>
          </label>
          <label>
            Contraseña
            <input
              type="password"
              value={nuevo.password}
              onChange={(e) => setNuevo({ ...nuevo, password: e.target.value })}
              autoComplete="new-password"
              required
            />
          </label>
          <button className="principal" type="submit" disabled={ocupado}>
            {ocupado ? "Guardando…" : "Agregar usuario"}
          </button>
        </form>
      </section>
    </div>
  );
}
