import type { Perfil } from "./api";

export type Rol = "admin" | "jefe" | "empleado";

export const ETIQUETA_ROL: Record<Rol, string> = {
  admin: "Administración",
  jefe: "Jefatura",
  empleado: "Empleado",
};

export const ROLES: { valor: Rol; etiqueta: string }[] = [
  { valor: "admin", etiqueta: ETIQUETA_ROL.admin },
  { valor: "jefe", etiqueta: ETIQUETA_ROL.jefe },
  { valor: "empleado", etiqueta: ETIQUETA_ROL.empleado },
];

function rolDe(perfil: Perfil | null): Rol | null {
  if (!perfil) return null;
  return perfil.rol === "admin" || perfil.rol === "jefe" ? perfil.rol : "empleado";
}

// Mismo criterio que core/models.py: tres fronteras y un solo lugar que las decide.
export function puedeAdministrar(perfil: Perfil | null): boolean {
  return rolDe(perfil) === "admin";
}

export function puedeGestionarNegocio(perfil: Perfil | null): boolean {
  const rol = rolDe(perfil);
  return rol === "admin" || rol === "jefe";
}

export function puedeOperar(perfil: Perfil | null): boolean {
  return rolDe(perfil) !== null;
}

export function etiquetaDeRol(rol: string): string {
  return ETIQUETA_ROL[rol as Rol] ?? rol;
}

export function etiquetaRol(perfil: Perfil): string {
  return etiquetaDeRol(perfil.rol);
}

export function rutaActual(): string {
  return window.location.pathname.replace(/\/+$/, "") || "/";
}

export type ClaveSeccion =
  | "recepcion"
  | "venta"
  | "deposito"
  | "conteo"
  | "precios"
  | "proveedores"
  | "cuentas"
  | "usuarios"
  | "producto";

export type Permiso = "operar" | "negocio" | "administrar";

export type Seccion = {
  clave: ClaveSeccion;
  ruta: string;
  etiqueta: string;
  permiso: Permiso;
  enMenu: boolean;
};

// La misma tabla decide el menú (enMenu) y el guard de rutas en App.tsx.
export const SECCIONES: Seccion[] = [
  { clave: "recepcion", ruta: "/recepcion", etiqueta: "Recibir", permiso: "operar", enMenu: true },
  { clave: "venta", ruta: "/venta", etiqueta: "Cobrar", permiso: "operar", enMenu: true },
  { clave: "deposito", ruta: "/deposito", etiqueta: "Depósito", permiso: "operar", enMenu: true },
  { clave: "conteo", ruta: "/conteo", etiqueta: "Conteo", permiso: "negocio", enMenu: true },
  { clave: "precios", ruta: "/precios", etiqueta: "Costos", permiso: "negocio", enMenu: true },
  {
    clave: "proveedores",
    ruta: "/proveedores",
    etiqueta: "Proveedores",
    permiso: "negocio",
    enMenu: true,
  },
  { clave: "cuentas", ruta: "/cuentas", etiqueta: "Cuentas", permiso: "negocio", enMenu: true },
  { clave: "usuarios", ruta: "/usuarios", etiqueta: "Usuarios", permiso: "administrar", enMenu: true },
  // Ficha de un artículo: se llega desde Depósito, no es una entrada del menú.
  { clave: "producto", ruta: "/producto", etiqueta: "Artículo", permiso: "operar", enMenu: false },
];

const PERMISOS: Record<Permiso, (perfil: Perfil | null) => boolean> = {
  operar: puedeOperar,
  negocio: puedeGestionarNegocio,
  administrar: puedeAdministrar,
};

export function puedeAbrir(perfil: Perfil | null, seccion: Seccion): boolean {
  return PERMISOS[seccion.permiso](perfil);
}

export function seccionParaRuta(ruta: string): Seccion | null {
  return SECCIONES.find((s) => ruta === s.ruta || ruta.startsWith(`${s.ruta}/`)) ?? null;
}

export function seccionesDelMenu(perfil: Perfil | null): Seccion[] {
  return SECCIONES.filter((s) => s.enMenu && puedeAbrir(perfil, s));
}

export function rutaDeEntrada(perfil: Perfil | null): string {
  return seccionesDelMenu(perfil)[0]?.ruta ?? "/";
}
