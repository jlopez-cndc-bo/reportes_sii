# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Ingenieros y analistas del CNDC (Comité Nacional de Despacho de Carga, Bolivia) que consultan reportes de operación, mediciones y fallas del sector eléctrico a diario, desde laptop o PC de escritorio, en la red interna. Gerencia y Presidencia que miran el tablero «Monitores» para las cifras clave del SIN. Otros públicos posibles (agentes del sector, operadores SCADA) no fueron confirmados como principales.

## Product Purpose

Reportes SII web migra a una aplicación web los reportes de la aplicación de escritorio WinForms del SII: energía, potencia, disponibilidad e indisponibilidades de centrales generadoras, fallas y datos SCADA, sobre una base Oracle de solo lectura. El éxito es que quien consulta obtenga la cifra o la tabla correcta, con su fuente y fecha, y pueda exportarla a Excel o a una lámina.

## Operating Context

Aplicación interna sin autenticación, servida por FastAPI detrás de nginx en la red del CNDC (React + Vite en el frontend, Highcharts para los gráficos). Módulos: Monitores (tablero ejecutivo del SIN), Reporte de la Operación, Sistema de Medición Comercial (SMEC), Sistema de Fallas, SCADA HFD e Informe de Mediano Plazo (IMP). Los reportes se arman con un árbol de componentes, un rango de fechas y opciones, y se exportan a Excel; Monitores genera además una lámina PNG de toda la página.

## Capabilities and Constraints

- Oracle en solo lectura; cada cifra debe mostrar su fuente y fecha; no se mezclan datos SMEC (oficial) y HFD (operativo).
- Tablas muy anchas con render paginado; los reportes exportan a Excel con el mismo formato que se ve.
- Los colores y tokens viven como variables CSS en `frontend/src/styles.css` (`:root`).
- La lámina PNG de Monitores y los Excel exportados deben seguir funcionando tras cualquier cambio visual.
- Pruebas e2e con Playwright (Monitores y SMEC) deben seguir pasando.

## Brand Commitments

Se conservan el logo y el nombre CNDC («Reportes CNDC»; logos en `frontend/src/assets/`). Paleta y tipografía pueden cambiar libremente, incluso salir del azul y naranja institucionales actuales. Se pidió incluir modo oscuro (hoy solo hay tema claro).

## Evidence on Hand

Aplicación en producción con datos reales en `http://proyectos.cndc.bo:8081/`; capturas posibles con Edge sin ventana. No hay guía de marca oficial más allá del logo y los dos colores institucionales ya usados.

## Product Principles

1. La cifra correcta primero: cada número muestra su fuente y su fecha.
2. Lo analítico se rotula como tal; lo oficial y lo operativo no se mezclan.
3. Herramienta de trabajo diario: legibilidad y densidad antes que ornamento.
4. Todo lo exportable (Excel, PNG) conserva lo que se ve en pantalla.

## Accessibility & Inclusion

Se mantiene el estándar actual: contraste AA (≥ 4,5:1 en textos, ≥ 3:1 en controles), foco visible y uso por teclado.
