---
version: 1
slug: "frontend-src-styles-css"
primary_target: "frontend/src/styles.css"
related_targets: []
---

# Surface brief: Reportes SII (toda la app web)

Modo: Operate. Rediseño visual completo (paleta, tipografía, tema claro y oscuro) manteniendo logo y nombre CNDC. Construcción code-led con el boceto elegido «g-institucional» (ya eliminado; ver DESIGN.md).

Audiencia y tarea: ingenieros/analistas del CNDC y Gerencia/Presidencia consultan reportes y el tablero Monitores a diario; la cifra correcta con su fuente y fecha es lo primero. Restricciones: contraste AA, lámina PNG y Excel intactos, pruebas e2e deben pasar, tablas muy anchas.

## Direction contract

THESIS: un informe institucional de operador de red: el verde azulado profundo ordena la navegación y una cinta de 12 meses bajo cada cifra da contexto; rechaza el tablero gris con acento azul genérico.
OWN-WORLD: riel verde azulado #0b3142, fondo gris azulado #eef3f5, tarjetas blancas con borde fino #d5e0e5, acento verde azulado #0a8a8a para series y selección, ámbar #f2a900 reservado a la punta/máximo; Libre Franklin en todo, cifras en 700 con unidad en gris; tema oscuro derivado (riel #071f2b, fondo #0c1a22, tarjetas #12262f) con los mismos roles.
STORY: quien entra reconoce en un vistazo el módulo activo, la cifra, su variación y su fuente; confía porque cada número muestra fuente y fecha; y puede exportar o sacar la lámina sin sorpresas.
FIRST VIEWPORT: riel de 232 px a la izquierda con el logo y los seis módulos (activo con barra ámbar a la izquierda); a la derecha título «Monitores» con selector de periodo arriba a la derecha, franja de alerta bajo el título, cuatro tarjetas con rótulo, cifra grande con unidad, variación y cinta de 12 meses (último mes en acento), curva de demanda con la punta en ámbar y tabla de fuentes debajo.
FORM: boceto elegido «Operador de red», dirección grounded de una mano «más seguro» solicitada por el usuario; seed:de99daedcd7beef7.
FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
