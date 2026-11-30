// Gráfico Highcharts con el tema de la app (licencia CNDC: Highcharts Core, sin Stock).
// Se carga diferido (React.lazy) para que Highcharts sólo baje con Monitores.
import { useEffect, useRef } from "react";
import Highcharts from "highcharts/esm/highcharts.js";
import "highcharts/esm/modules/accessibility.js";
import "highcharts/esm/modules/exporting.js";
import "highcharts/esm/modules/offline-exporting.js";
import { CHART_COLORS } from "./Chart";

Highcharts.setOptions({
  colors: CHART_COLORS,
  chart: {
    style: { fontFamily: "Saira, 'Segoe UI', system-ui, sans-serif" },
    backgroundColor: "transparent",
    animation: false,
    spacing: [8, 4, 8, 4],
  },
  title: { text: undefined },
  credits: { enabled: false },
  legend: { enabled: false, itemStyle: { color: "#33485f", fontWeight: "500" } },
  xAxis: { lineColor: "#c3c2b7", tickLength: 0, labels: { style: { color: "#5f7189", fontSize: "11px" } } },
  yAxis: {
    title: { text: undefined }, gridLineColor: "#e3ebf4",
    labels: { style: { color: "#5f7189", fontSize: "11px" } },
  },
  tooltip: { backgroundColor: "#ffffff", borderColor: "#d3dfec", borderRadius: 8, shadow: false, style: { color: "#10294a" } },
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
  useEffect(() => {
    const chart = Highcharts.chart(ref.current, options);
    return () => chart.destroy();
  }, [options]);
  return <div ref={ref} className={className} />;
}
