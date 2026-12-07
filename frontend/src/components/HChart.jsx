// Gráfico Highcharts con el tema de la app (licencia CNDC: Highcharts Core, sin Stock).
// Se carga diferido (React.lazy) para que Highcharts sólo baje con Monitores.
import { useEffect, useRef, useState } from "react";
import Highcharts from "highcharts/esm/highcharts.js";
import "highcharts/esm/modules/accessibility.js";
import "highcharts/esm/modules/exporting.js";
import "highcharts/esm/modules/offline-exporting.js";
import { CHART_COLORS } from "./Chart";

// Colores del tema: "var(--x)" se resuelve contra el CSS vigente al crear el gráfico
// (Highcharts pinta atributos SVG, que no entienden var()); ver resolver().
const TEMA = {
  colors: CHART_COLORS,
  chart: { style: { fontFamily: "'Libre Franklin', 'Segoe UI', system-ui, sans-serif" } },
  legend: { itemStyle: { color: "var(--ink-soft)", fontWeight: "500" }, itemHoverStyle: { color: "var(--ink)" } },
  xAxis: { lineColor: "var(--line-strong)", labels: { style: { color: "var(--muted)", fontSize: "11px" } } },
  yAxis: { gridLineColor: "var(--line)", labels: { style: { color: "var(--muted)", fontSize: "11px" } } },
  tooltip: { backgroundColor: "var(--panel)", borderColor: "var(--line-strong)", style: { color: "var(--ink)" } },
  navigation: {
    menuStyle: { background: "var(--panel)", border: "1px solid var(--line-strong)" },
    menuItemStyle: { color: "var(--ink)" },
    menuItemHoverStyle: { background: "var(--tint)", color: "var(--ink)" },
  },
  exporting: {
    // La descarga PNG/SVG lleva fondo propio (el gráfico en pantalla es transparente).
    // Colores fijos (no del tema): el PNG/SVG se pega en informes, siempre sobre blanco.
    chartOptions: {
      chart: { backgroundColor: "#ffffff" },
      title: { style: { color: "#13262f" } }, caption: { style: { color: "#4a6672" } },
      xAxis: { labels: { style: { color: "#4a6672" } }, lineColor: "#6f8791" },
      yAxis: { labels: { style: { color: "#4a6672" } }, gridLineColor: "#d5e0e5" },
      legend: { itemStyle: { color: "#13262f" } },
    },
    buttons: {
      contextButton: {
        symbolStroke: "var(--ink)", y: -14,
        theme: { fill: "var(--panel)", stroke: "var(--line-strong)", states: { hover: { fill: "var(--tint)", stroke: "var(--line-strong)" } } },
      },
    },
  },
};

function resolver(v, cs) {
  if (typeof v === "string") {
    return v.startsWith("var(--") ? cs.getPropertyValue(v.slice(4, -1)).trim() : v;
  }
  if (Array.isArray(v)) return v.map((x) => resolver(x, cs));
  if (v && typeof v === "object" && Object.getPrototypeOf(v) === Object.prototype) {
    return Object.fromEntries(Object.entries(v).map(([k, x]) => [k, resolver(x, cs)]));
  }
  return v;
}

// Cambio de tema (atributo data-theme en <html>) → rehacer el gráfico.
function useTema() {
  const clave = () => `${document.documentElement.dataset.theme}/${document.documentElement.dataset.paleta}`;
  const [t, setT] = useState(clave);
  useEffect(() => {
    const o = new MutationObserver(() => setT(clave()));
    o.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme", "data-paleta"] });
    return () => o.disconnect();
  }, []);
  return t;
}

Highcharts.setOptions({
  chart: { backgroundColor: "transparent", animation: false, spacing: [34, 4, 8, 4] },
  title: { text: undefined },
  credits: { enabled: false },
  legend: { enabled: false },
  xAxis: { tickLength: 0 },
  yAxis: { title: { text: undefined } },
  tooltip: { borderRadius: 8, shadow: false },
  // Sin animación de entrada: la lámina PNG (html-to-image) capturaría gráficos a medio dibujar.
  plotOptions: { series: { animation: false } },
  // Exportación en el navegador: nunca al servidor de Highcharts (la app es de red interna).
  exporting: {
    fallbackToExportServer: false,
    buttons: { contextButton: { menuItems: ["downloadPNG", "downloadSVG"] } },
  },
  lang: {
    locale: "es-BO",
    decimalPoint: ",",
    thousandsSep: ".",
    numericSymbols: null,
    months: ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
      "septiembre", "octubre", "noviembre", "diciembre"],
    shortMonths: ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"],
    weekdays: ["domingo", "lunes", "martes", "miércoles", "jueves", "viernes", "sábado"],
    contextButtonTitle: "Descargar gráfico",
    downloadPNG: "Descargar PNG",
    downloadSVG: "Descargar SVG",
    loading: "Cargando…",
    noData: "Sin datos",
    accessibility: {
      chartContainerLabel: "{title}. Gráfico interactivo.",
      defaultChartTitle: "Gráfico",
      svgContainerLabel: "Gráfico interactivo",
      graphicContainerLabel: "Gráfico",
      credits: "",
      screenReaderSection: {
        beforeRegionLabel: "",
        afterRegionLabel: "",
        endOfChartMarker: "Fin del gráfico.",
      },
      legend: { legendLabel: "Leyenda", legendItem: "Mostrar u ocultar {itemName}" },
      exporting: { chartMenuLabel: "Menú del gráfico", menuButtonLabel: "Ver menú del gráfico" },
    },
  },
});

export default function HChart({ options, className }) {
  const ref = useRef(null);
  const tema = useTema();
  useEffect(() => {
    const cs = getComputedStyle(document.documentElement);
    const chart = Highcharts.chart(ref.current, resolver(Highcharts.merge(TEMA, options), cs));
    return () => chart.destroy();
  }, [options, tema]);
  return <div ref={ref} className={className} />;
}
