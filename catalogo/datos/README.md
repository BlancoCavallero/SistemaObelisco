# Dataset inicial del catálogo

`catalogo_inicial.json` es la entrada de `cargar_catalogo` (T10) y se extrajo de los
archivos de `docs/catalogos/` (ignorados por git):

| Fuente | Páginas | Aporte |
|---|---:|---|
| `Catálogo MASSA MUEBLES Linea Paraiso.pdf` | 19 | 15 productos, categoría `Muebles` |
| `FIR 24 - CATÁLOGO EXTERIOR 2026.pdf` | 15 | 17 productos, categoría `Exterior` |
| `WhatsApp Image 2026-11-18 at 4.11.31 PM.jpeg` | — | Lustres de madera; no aporta productos ni colores válidos |

## Esquema

```json
{
  "fuentes": ["<nombre de archivo>", "..."],
  "categorias": [{"nombre": "..."}],
  "tipos": [{"categoria": "...", "nombre": "..."}],
  "colores": [{"valor": "...", "etiqueta": "..."}],
  "productos": [
    {
      "categoria": "...",
      "tipo": "...",
      "modelo": "...",
      "color": "..." ,
      "alto_cm": 0,
      "ancho_cm": 0,
      "largo_cm": 0,
      "profundidad_cm": 0,
      "precio_lista": null,
      "fuente": "<archivo> p.<n>",
      "notas": "..."
    }
  ]
}
```

- Medidas siempre en centímetros enteros. Los `.5` se redondean hacia arriba
  (`142,5 cm` → `143 cm`).
- `profundidad_cm` es la columna opcional de T8 y solo se llena cuando el catálogo la
  informa como `Prof` (FIR). No se duplica en `ancho_cm`/`largo_cm`.
- `color` solo puede ser un `valor` de `COLORES` (`catalogo/models.py`) o `null`.
- `precio_lista` es un decimal como string (`"123456.00"`) o `null`; aquí es `null`
  en los 32 productos porque ningún catálogo trae precios.
- `notas` documenta interpretaciones de medidas, errores de tipeo y datos ausentes.
- Los `colores` son la semilla completa de los 15 `COLORES` actuales; ningún catálogo
  asignó color a un producto.

## Reglas de extracción

- MASSA no rotula las medidas. Se interpretó por tipo de mueble (altura de mesa
  comedor 79 cm; mesas de centro 45/35 cm; pies 40/60 cm etc.) y se dejó la
  interpretación en `notas`. En piezas circulares o cuadradas donde el catálogo da un
  solo lado/diámetro, se usó para `ancho_cm` y `largo_cm`.
- El catálogo MASSA contiene errores de tipeo `1,80cm` y `1.20cm` para medidas en
  metros; se interpretaron como `180 cm` y `120 cm` respectivamente y quedó anotado.
- FIR rotula `Alto`, `Ancho`, `Largo` y `Prof`. Cuando falta una de las tres medidas
  obligatorias, queda `null` y anotado; no se infiere.
- `Camastro Circular` informa `Diámetro: 60cm`; se usó 60 cm para ancho y largo.
  `Camastro Cuadrado` solo informa `Ancho: 60cm`; el largo quedó `null`.
- `Barra desayunadora` y su `banqueta` se registran como dos filas (tipos distintos)
  con las medidas que da la misma página.
- Los `Living 001/002/003` son conjuntos sin medidas propias en el catálogo; se
  incluyen con medidas `null` para decisión de T10. El texto del Living 001 menciona
  un sillón de dos cuerpos, pero la ficha detallada se titula `Sofá Tres Cuerpos 001`.

## Imagen de WhatsApp

La imagen fue OCR-eada y revisada visualmente. Su texto relevante es:

> LUSTRE EN PARAÍSO
> PETIRIBÍ
> HABANO CLARO
> NÓRDICO
> Las tonalidades pueden variar levemente según las vetas naturales de cada pieza de
> madera y la iluminación.

Son nombres de lustres/acabados de madera, no productos ni valores de `COLORES`; no se
agregaron como colores.
