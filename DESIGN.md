---
name: Reportes SII (CNDC)
description: Informe institucional de operador de red; riel verde azulado, fondo gris azulado, ámbar sólo para la punta.
colors:
  rail: "#0b3142"
  rail-hover: "#124a60"
  rail-line: "#1d4a5e"
  rail-ink: "#dbe9ee"
  rail-muted: "#a9c4cd"
  brand: "#0a7e7e"
  brand-dark: "#086565"
  brand-ink: "#ffffff"
  accent-soft: "#d8eeee"
  mark-amber: "#f2a900"
  bg: "#eef3f5"
  tint: "#e6eef1"
  tint-strong: "#d5e6ea"
  panel: "#ffffff"
  ink: "#13262f"
  ink-soft: "#2e4650"
  muted: "#4a6672"
  muted-soft: "#4f6b77"
  line: "#d5e0e5"
  line-soft: "#e6eef1"
  line-strong: "#6f8791"
  ok: "#0b7a5a"
  good-ink: "#0a6b4a"
  good-bg: "#e3f3ec"
  warn: "#8a5a00"
  warn-ink: "#7a5600"
  warn-bg: "#fff7e0"
  warn-line: "#f0d58a"
  danger: "#c0392b"
  danger-ink: "#a11a15"
  danger-bg: "#fdecea"
  danger-line: "#f0b5b0"
  neutral-bg: "#e9eff2"
  hit: "#fff3bf"
  edited-bg: "#e3f3ec"
  chart-line: "#0a7e7e"
  chart-bar: "#4f9a9a"
  chart-bar-parcial: "#2f7f7f"
  chart-ink: "#0b3142"
  cat-1: "#2a78d6"
  cat-2: "#1baf7a"
  cat-3: "#c28200"
  cat-4: "#008300"
  cat-5: "#4a3aa7"
  cat-6: "#e34948"
  cat-7: "#e87ba4"
  cat-8: "#eb6834"
  cat-termo: "#8094ac"
  cat-otro: "#7d93a1"
typography:
  display:
    fontFamily: "Libre Franklin, Segoe UI, system-ui, sans-serif"
    fontSize: "42px"
    fontWeight: 700
    lineHeight: 1.05
    letterSpacing: "-0.01em"
  headline:
    fontFamily: "Libre Franklin, Segoe UI, system-ui, sans-serif"
    fontSize: "22px"
    fontWeight: 600
    lineHeight: 1.2
  title:
    fontFamily: "Libre Franklin, Segoe UI, system-ui, sans-serif"
    fontSize: "16px"
    fontWeight: 600
    lineHeight: 1.35
  body:
    fontFamily: "Libre Franklin, Segoe UI, system-ui, sans-serif"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: 1.35
  label:
    fontFamily: "Libre Franklin, Segoe UI, system-ui, sans-serif"
    fontSize: "12px"
    fontWeight: 600
    lineHeight: 1.35
rounded:
  xs: "4px"
  sm: "6px"
  md: "8px"
  lg: "12px"
  xl: "16px"
spacing:
  xs: "6px"
  sm: "10px"
  md: "16px"
  lg: "20px"
components:
  button-primary:
    backgroundColor: "{colors.brand}"
    textColor: "{colors.brand-ink}"
    rounded: "{rounded.md}"
    height: "40px"
    padding: "0 16px"
  button-primary-hover:
    backgroundColor: "{colors.brand-dark}"
  button-secondary:
    backgroundColor: "{colors.panel}"
    textColor: "{colors.brand-dark}"
    rounded: "{rounded.md}"
    height: "40px"
    padding: "0 16px"
  pill-btn:
    backgroundColor: "{colors.panel}"
    textColor: "{colors.ink}"
    rounded: "{rounded.sm}"
    height: "28px"
    padding: "0 12px"
  field:
    backgroundColor: "{colors.panel}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    height: "34px"
    padding: "0 9px"
  rail-module-active:
    backgroundColor: "{colors.brand}"
    textColor: "{colors.brand-ink}"
    rounded: "{rounded.md}"
    height: "36px"
  card:
    backgroundColor: "{colors.panel}"
    textColor: "{colors.ink}"
    rounded: "{rounded.lg}"
    padding: "18px 20px"
  table-head:
    backgroundColor: "{colors.tint}"
    textColor: "{colors.ink}"
    typography: "{typography.label}"
    padding: "6px 9px"
---

# Design System: Reportes SII (CNDC)

## Overview

**Creative North Star: "Operador de red"**

Un informe institucional de operador de red. El verde azulado profundo del riel ordena la navegación; el resto es una superficie gris azulada con tarjetas blancas de borde fino, donde la cifra correcta, su variación, su fuente y su fecha son lo primero. Es una herramienta de lectura diaria para ingenieros del CNDC y para Gerencia: densa pero calmada, sin decoración que compita con el dato.

La personalidad es sobria y de una sola mano: una tipografía (Libre Franklin), un acento (verde azulado) y una reserva cromática (el ámbar, que señala la punta). Existe tema claro y oscuro con los mismos roles; el oscuro es derivado, no un diseño aparte. Se rechaza el tablero gris con acento azul genérico.

**Key Characteristics:**
- Riel de navegación verde azulado de 232 px, el ancla visual de toda la app.
- Tres columnas: riel, panel de consulta (328 px) y resultados.
- Cifras en peso 700 con la unidad en gris y números tabulares.
- Bordes de controles con contraste mínimo 3:1; texto 4,5:1 o más.
- Tema por atributo `data-theme` en `<html>`; todo color sale de variables CSS.

## Colors

Paleta de verdes azulados fríos y neutros azulados, con un único ámbar y una paleta categórica aparte para gráficos.

### Primary
- **Verde Azulado de Acción** (#0a7e7e): botón primario, módulo activo, segmento activo, borde de cabecera de tabla, línea de series en gráficos. Texto blanco encima (≥4,5:1). Oscuro: #25b7b7 con texto #03171c.
- **Verde Azulado Profundo** (#086565): hover del primario y color de títulos, enlaces y rótulos de acción. Oscuro: #1a9c9c.
- **Fondo de Selección** (#d8eeee): selección de texto (`::selection`). Oscuro: #123a42.

### Secondary
- **Riel Verde Azulado** (#0b3142): fondo del riel y tinta de series del gráfico (`--chart-ink`). Con `--rail-hover` #124a60, `--rail-line` #1d4a5e, tinta #dbe9ee y tinta atenuada #a9c4cd. Oscuro: riel #071f2b, hover #0f3a4b, línea #17394a, atenuada #8fb0bb.

### Tertiary
- **Ámbar de Punta** (#f2a900, `--mark` y `--chart-punta`, igual en ambos temas): ver regla abajo.

### Neutral
- **Gris Azulado de Fondo** (#eef3f5): fondo de la app y de Monitores (`--bg`, `--page-bg`). Oscuro #0c1a22.
- **Tinte de Consulta** (#e6eef1): panel de consulta, cabecera y pie de tabla, hover de filas. Selección fuerte #d5e6ea. Oscuro #0f2029 y #1a3541.
- **Panel Blanco** (#ffffff): tarjetas, tablas, campos. Oscuro #12262f.
- **Tinta** (#13262f), **Tinta Suave** (#2e4650), **Gris de Apoyo** (#4a6672), **Gris de Ceros** (#4f6b77): texto principal, secundario, rótulos y ceros de tabla. Oscuro: #e6eef2, #bcd0d8, #9db4bd, #8aa3ad.
- **Líneas** (#d5e0e5 borde, #e6eef1 interna, #6f8791 borde de controles): oscuro #24404c, #1b3340, #5f7f8c.
- **Estados**: verde ok #0b7a5a (la comparación que mejora usa #0a6b4a sobre #e3f3ec porque el ok no llega a 4,5:1 sobre blanco), aviso #8a5a00 sobre #fff7e0, error #c0392b con fondo #fdecea y tinta #a11a15. Cada uno tiene su variante oscura. Celda corregida por un operador: #e3f3ec más el glifo `*`.

### Categóricos de gráficos
`--cat-1` a `--cat-8` (#2a78d6, #1baf7a, #c28200, #008300, #4a3aa7, #e34948, #e87ba4, #eb6834) más `--cat-termo` (#8094ac) y `--cat-otro` (#7d93a1). El orden es fijo: los colores siguen a la serie, nunca se ciclan. En Monitores el color va por tecnología, no por orden: térmica `--cat-termo`, hidro `--cat-1`, eólica `--cat-2`, solar `--cat-3`, biomasa `--cat-4`, otras `--cat-otro`. Series de un solo color: `--chart-line` #0a7e7e, `--chart-bar` #4f9a9a, parcial `--chart-bar-parcial` #2f7f7f. Hay variante oscura de cada uno.

### Named Rules
**The Ámbar de Punta Rule.** El ámbar #f2a900 marca la punta o el máximo. Excepciones conocidas y aceptadas, todas puntos o etiquetas pequeñas sobre el riel: la etiqueta «beta» del módulo, el punto de estado de Oracle (ámbar cuando no hay conexión confirmada, verde #4fd1a1 cuando sí) y el punto del reporte activo. Ningún relleno, botón ni texto corrido va en ámbar.

**The Variable Rule.** Ningún componente fija un hex; todo pasa por `var(--…)`. Los gráficos Highcharts resuelven esas variables contra el CSS vigente al crearse y se rehacen al cambiar `data-theme`.

## Typography

**Display Font:** Libre Franklin (con Segoe UI, system-ui, sans-serif)
**Body Font:** Libre Franklin (misma familia)

**Character:** una sola grotesca humanista autoalojada (fuente variable, pesos 400 a 800, dos subconjuntos latin y latin-ext, `font-display: swap`). La jerarquía sale del peso y del tamaño, no de cambiar de familia.

### Hierarchy
- **Display** (700, 42px, 1.05): cifra hero de una tarjeta de Monitores, con la unidad en 15px peso 500 gris.
- **Headline** (600, 22px y 20px): título de Monitores (22px) y título del panel de consulta (20px), en verde azulado profundo.
- **Title** (600, 16px a 18px): título de sección y de lámina de Monitores, título de indicador, encabezados de modal (17px).
- **Body** (400, 14px, 1.35): base de la app; tablas y controles en 13px.
- **Label** (600, 12px a 13px): rótulos de bloque, cabeceras de tabla, grupos del riel, etiquetas de campo en gris.

### Named Rules
**The Cifra Rule.** Toda cifra lleva `font-variant-numeric: tabular-nums`, va en peso 600 o 700 y su unidad queda en gris, más chica y en peso 500.

## Layout

Armazón de tres columnas en flex: riel fijo de 232 px, panel de consulta de 328 px (colapsable a una franja de 48 px con texto vertical) y área de resultados flexible con relleno 14px 18px. Los módulos se montan en paralelo y se ocultan para preservar su estado. Ritmo de espacio observado: 6, 8, 10, 12, 16, 18 y 20 px. En Monitores, las tarjetas van en rejilla de 3 columnas (16px de separación) con tarjetas de ancho doble (`span 2`); la franja «ahora» usa 1,3fr/1fr/1fr.

Responsive: a 1200px las rejillas de Monitores bajan a 2 columnas; a 920px las tres columnas se apilan (riel y consulta a ancho completo, franjas en fila); a 720px todo pasa a una columna. Las tablas muy anchas se desplazan dentro de su contenedor con la primera columna fija.

## Elevation & Depth

Casi plano, con capas tonales. La profundidad se da por el contraste entre el fondo gris azulado y las tarjetas blancas con borde fino. Sólo las tarjetas de Monitores llevan sombra ambiental muy suave, y los modales una sombra más marcada.

### Shadow Vocabulary
- **Tarjeta** (`box-shadow: 0 1px 2px rgba(11,49,66,.06), 0 6px 20px rgba(11,49,66,.06)`): `.mon-card`. Oscuro: negro a .3 y .25.
- **Modal** (`box-shadow: 0 8px 28px rgba(11,49,66,.2)`): diálogos de ayuda y buscador. Oscuro: negro a .5.

### Named Rules
**The Borde Primero Rule.** Una superficie se separa del fondo con un borde de 1px (`--line`) y, a lo sumo, la sombra de tarjeta. Sin sombras duras ni desplazadas.

## Shapes

Esquinas suaves y consistentes. Radios: 4px en celdas de árbol, entradas de tabla y toggles pequeños; 6px en controles pequeños (botones pill, segmentos, iconos); 8px en botones, campos, tablas y bloques; 12px en tarjetas y modales; 16px declarado para tarjetas grandes (`--radius-xl`). Las chips de comparación son píldoras (999px). Los bordes de controles usan `--line-strong` (3:1); los de contenedores, `--line`. Estados vacíos y notas usan borde punteado. El foco visible es un contorno de 2px en verde azulado con 2px de separación (ámbar sobre el riel).

## Components

### Buttons
- **Shape:** esquinas de 8px; los pequeños (pill, mini) de 6px.
- **Primary:** fondo verde azulado de acción (#0a7e7e), texto blanco, 40px de alto, relleno 0 16px, peso 600. Hover: fondo #086565.
- **Secondary:** fondo blanco, borde #6f8791, texto verde azulado profundo; hover con borde verde azulado y fondo de tinte.
- **Pill / Mini:** 28px de alto, 12px de texto, radio 6px. Sobre el riel son transparentes con borde atenuado.
- **Icono:** 30x30, radio 6px, sin fondo; hover con selección fuerte. La variante primaria lleva fondo verde azulado.
- **Disabled:** opacidad .5, cursor `not-allowed`.

### Segmentados
Fila con borde de 1px y relleno de 2px; el segmento activo (`.seg--on`, y `aria-pressed` en el selector de periodo de Monitores) lleva fondo verde azulado y texto blanco en peso 600.

### Cards / Containers
- **Corner Style:** 12px (`--radius-lg`).
- **Background:** blanco; el bloque «ahora» de Monitores usa el tinte y bloques internos blancos de 8px.
- **Shadow Strategy:** sombra de tarjeta (ver Elevation).
- **Border:** 1px `--line`.
- **Internal Padding:** 18px 20px; separación interna de 6px.

### Inputs / Fields
- **Style:** 34px de alto, borde 1px `--line-strong`, fondo blanco, radio 8px, relleno 0 9px; etiqueta superior de 13px en gris.
- **Focus:** contorno de 2px verde azulado; el cursor de texto también es verde azulado.
- **Error / Disabled:** deshabilitado con fondo `--line-soft` y texto gris; inválido con borde `--danger` y fondo `--danger-bg`.

### Navigation (riel)
Riel de 232 px en `--rail` con el logo CNDC sobre un bloque blanco de 8px de radio (para no alterarlo). Módulos como botones de 36px: reposo en tinta del riel, hover `--rail-line`, activo con fondo verde azulado de acción y texto blanco en peso 700. Los reportes listan bajo cada módulo, agrupados con rótulos de 12px atenuados; el reporte activo lleva fondo `--rail-hover`, peso 600 y un punto ámbar de 7px a la izquierda. El pie trae el estado de Oracle, la guía rápida y el interruptor de tema. En pantallas angostas se apila.

### Tabla de resultados
Tabla de 13px con números tabulares, celdas con relleno 6px 9px y líneas internas `--line-soft`. La cabecera es fija, sobre tinte, con un borde inferior de 2px verde azulado; la fila de totales es fija abajo con borde superior de 2px verde azulado. La primera columna queda fija al desplazar. Números alineados a la derecha; ceros en gris de ceros; negativos en rojo. Hover de fila con tinte. En el drill-down, el nivel 0 va en peso 600 sobre tinte. Contenedor con borde `--line` y radio 8px.

### Gráficos
SVG propio (`Chart.jsx`) y Highcharts (`HChart.jsx`) comparten `--cat-*` y las mismas variables de texto y de rejilla (`--muted`, `--line`, `--line-strong`). Fondo transparente en pantalla y `--panel` al exportar. La punta SMEC es un marcador cuadrado ámbar (`--chart-punta`) con borde `--chart-ink`; la serie principal de demanda va en `--chart-ink`. Sin animación de entrada, porque la lámina PNG captura el DOM.

### Chips de comparación
Píldora con números tabulares y 12px: mejor en verde, peor en rojo, neutro en gris azulado. El color nunca va solo: acompaña al signo y al valor.

## Do's and Don'ts

### Do:
- **Do** usar siempre `var(--…)` para color; añadir un rol nuevo en `:root` y en `:root[data-theme="dark"]` a la vez.
- **Do** reservar el ámbar #f2a900 para la punta/máximo y las tres excepciones aceptadas (etiqueta «beta», punto de Oracle, punto del reporte activo).
- **Do** mantener radios de 8px en botones y campos, 6px en controles pequeños y 12px en tarjetas.
- **Do** mostrar cada cifra con su unidad en gris, números tabulares y su fuente y fecha cerca.
- **Do** conservar el contraste: texto 4,5:1 o más, bordes de controles 3:1 o más, en ambos temas.
- **Do** respetar `prefers-reduced-motion` en toda transición o animación.

### Don't:
- **Don't** usar ámbar como relleno, botón o texto corrido, ni como color de serie fuera de la punta.
- **Don't** pasar un hex a Highcharts sin pasar por `var(--…)`; no entiende `var()` por sí mismo y `HChart` lo resuelve al crear el gráfico.
- **Don't** ciclar los colores categóricos; siguen a la serie o a la tecnología.
- **Don't** añadir sombras duras o desplazadas, ni más de una familia tipográfica.
- **Don't** indicar un estado sólo con color; acompáñalo de texto o glifo (como el `*` de celda corregida).
- **Don't** volver a un tablero gris con acento azul genérico.
