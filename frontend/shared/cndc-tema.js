/* CNDC: tema (Petróleo/Grafito x claro/oscuro) sin framework. Cargar en <head>, sin defer, para evitar el destello.
   Mismas claves que Reportes: ui.tema = "light"|"dark", ui.paleta = "teal"|"coral". Mismo origen => preferencia compartida. */
(function () {
  var h = document.documentElement;
  function leer(k) { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } }
  function guardar(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* no se recuerda */ } }
  function aplicar() {
    var oscuro = leer("ui.tema") === "dark";
    h.dataset.theme = oscuro ? "dark" : "light";
    h.setAttribute("data-bs-theme", oscuro ? "dark" : "light"); // Bootstrap 5.3 (SIGE)
    if (leer("ui.paleta") === "coral") h.dataset.paleta = "coral"; else delete h.dataset.paleta;
  }
  aplicar();
  window.addEventListener("storage", aplicar); // otra pestaña cambió el tema
  window.CNDC = window.CNDC || {};
  window.CNDC.tema = {
    oscuro: function () { return h.dataset.theme === "dark"; },
    grafito: function () { return h.dataset.paleta === "coral"; },
    alternar: function () { guardar("ui.tema", h.dataset.theme === "dark" ? "light" : "dark"); aplicar(); },
    paleta: function (grafito) { guardar("ui.paleta", grafito ? "coral" : "teal"); aplicar(); }
  };
})();
