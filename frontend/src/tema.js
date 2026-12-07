import { useSyncExternalStore } from "react";

// Alterna claro/oscuro: atributo data-theme en <html> (lo lee styles.css y HChart) y se recuerda en localStorage.
// El estado vive en el atributo, así todos los botones (uno por módulo montado) quedan sincronizados.
const html = document.documentElement;
const suscribir = (cb) => {
  const o = new MutationObserver(cb);
  o.observe(html, { attributes: true, attributeFilter: ["data-theme"] });
  return () => o.disconnect();
};
const leer = () => (html.dataset.theme === "dark" ? "dark" : "light");

export function useTema() {
  const tema = useSyncExternalStore(suscribir, leer);
  const alternar = () => {
    const nuevo = tema === "dark" ? "light" : "dark";
    html.dataset.theme = nuevo;
    try { localStorage.setItem("ui.tema", JSON.stringify(nuevo)); } catch { /* no se recuerda */ }
  };
  return [tema, alternar];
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
