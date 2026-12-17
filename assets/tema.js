/* Modo claro/oscuro: sigue al sistema y deja que cada visitante elija con el botón .tema (se guarda en este navegador). */
(function () {
  var raiz = document.documentElement, clave = "tema";
  try { var g = localStorage.getItem(clave); if (g === "claro" || g === "oscuro") raiz.dataset.tema = g; } catch (e) {}
  function oscuroAhora() {
    return raiz.dataset.tema ? raiz.dataset.tema === "oscuro" : matchMedia("(prefers-color-scheme: dark)").matches;
  }
  function pintar(b) {
    var o = oscuroAhora();
    b.textContent = o ? "☀" : "☾";
    b.setAttribute("aria-label", o ? "Cambiar a modo claro" : "Cambiar a modo oscuro");
  }
  document.addEventListener("DOMContentLoaded", function () {
    var botones = document.querySelectorAll(".tema");
    try {
      matchMedia("(prefers-color-scheme: dark)").addEventListener("change", function () { botones.forEach(pintar); });
    } catch (e) {}
    botones.forEach(function (b) {
      pintar(b);
      b.addEventListener("click", function () {
        raiz.dataset.tema = oscuroAhora() ? "claro" : "oscuro";
        try { localStorage.setItem(clave, raiz.dataset.tema); } catch (e) {}
        botones.forEach(pintar);
      });
    });
  });
})();
