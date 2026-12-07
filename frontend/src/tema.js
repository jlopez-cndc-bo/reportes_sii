import { useSyncExternalStore } from "react";

// Alterna claro/oscuro: atributo data-theme en <html> (lo lee styles.css y HChart) y se recuerda en localStorage.
// El estado vive en el atributo, así todos los botones (uno por módulo montado) quedan sincronizados.
const html = document.documentElement;
const suscribir = (cb) => {
  const o = new MutationObserver(cb);
  o.observe(html, { attributes: true, attributeFilter: ["data-theme", "data-paleta"] });
  return () => o.disconnect();
};
const leer = () => (html.dataset.theme === "dark" ? "dark" : "light");
const leerPaleta = () => (html.dataset.paleta === "coral" ? "coral" : "teal");

export function useTema() {
  const tema = useSyncExternalStore(suscribir, leer);
  const alternar = () => {
    const nuevo = tema === "dark" ? "light" : "dark";
    html.dataset.theme = nuevo;
    try { localStorage.setItem("ui.tema", JSON.stringify(nuevo)); } catch { /* no se recuerda */ }
  };
  return [tema, alternar];
}

// Paleta de color: "teal" (por defecto, sin atributo) o "coral" (Grafito y coral). Independiente del tema claro/oscuro.
export function usePaleta() {
  const paleta = useSyncExternalStore(suscribir, leerPaleta);
  const cambiar = (nueva) => {
    if (nueva === "coral") html.dataset.paleta = "coral"; else delete html.dataset.paleta;
    try { localStorage.setItem("ui.paleta", JSON.stringify(nueva)); } catch { /* no se recuerda */ }
  };
  return [paleta, cambiar];
}

// Corre `fn` con el tema claro (para descargas que se pegan en informes) y restaura el tema después.
// Los gráficos se rehacen al cambiar el atributo, de ahí la espera.
export async function conTemaClaro(fn) {
  const previo = html.dataset.theme;
  if (previo !== "dark") return fn();
  html.dataset.theme = "light";
  try {
    await new Promise((r) => setTimeout(r, 400));
    return await fn();
  } finally {
    html.dataset.theme = previo;
  }
}
