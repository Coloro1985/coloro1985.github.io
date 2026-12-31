/* Portada animada: atardece y anochece en la ventana, sale vapor de la taza, se escribe código y Claudio pestañea.
   Todo se dibuja sobre el retrato original (800 x 800); las piezas salen de herramientas/escritorio.py. */
(function () {
  'use strict';
  var foto = document.querySelector('#retrato img'), cv = document.getElementById('escritorio'), boton = document.querySelector('.pausa');
  var quieto = matchMedia('(prefers-reduced-motion: reduce)');
  if (!foto || !cv || !cv.getContext) return;
  var x = cv.getContext('2d'), L = 800, VW = 340, VH = 345, piezas = new Image();
  var CICLO = 40, reloj = 0, seg = 0, ultimo = 0, activo = false, visible = true, pausado = false, volver = false, lente = null;
  var noche, zona, zx;
  function lienzo(w, h) { var c = document.createElement('canvas'); c.width = w; c.height = h; return c; }
  function lim(n) { return Math.max(0, Math.min(1, n)); }
  function suave(n) { n = lim(n); return n * n * (3 - 2 * n); }
  function azar(n) { var v = Math.sin(n * 91.7) * 43758.5; return v - Math.floor(v); }

  /* La pieza de noche se calcula una vez: baja la luz de todo menos la ventana y el monitor */
  function preparar() {
    noche = lienzo(L, L); var n = noche.getContext('2d');
    n.drawImage(foto, 0, 0, L, L);
    n.globalCompositeOperation = 'multiply'; n.fillStyle = '#8580cf'; n.fillRect(0, 0, L, L);
    n.globalCompositeOperation = 'source-over';
    n.drawImage(foto, 570, 231, 132, 137, 570, 231, 132, 137);
    /* la oreja tapa una esquina del monitor: esa parte también se oscurece */
    n.globalCompositeOperation = 'multiply'; n.fillStyle = '#8580cf'; n.fillRect(570, 256, 13, 112);
    n.globalCompositeOperation = 'source-over';
    n.drawImage(piezas, 0, 0, VW, VH, 0, 0, VW, VH);
    zona = lienzo(VW, VH); zx = zona.getContext('2d');
  }

  var VENTANAS = [[138,268],[144,276],[138,296],[144,304],[204,276],[210,292],[204,304],[172,298],[184,304],[114,304],[232,298],[238,306],[150,328],[180,330],[222,328]];
  var ESTRELLAS = [[44,12],[150,34],[228,12],[292,34],[64,62],[118,90],[150,66],[36,92],[88,116],[140,144],[214,142],[52,148],[110,172],[228,172]];

  /* 0-15 baja el sol, 11-18 oscurece, 18-29 es de noche, 29-36 amanece y vuelve al punto de partida */
  function cielo() {
    var k = Math.round((suave((reloj - 11) / 7) - suave((reloj - 29) / 6)) * 16) / 16;
    var baja = lim(reloj / 15) - suave((reloj - 30) / 8);
    x.drawImage(piezas, VW * 2, 0, VW, VH, 0, 0, VW, VH);
    zx.globalCompositeOperation = 'source-over'; zx.clearRect(0, 0, VW, VH);
    zx.drawImage(piezas, VW * 3, 0, 54, 54, 82, Math.round((180 + baja * 62) / 2) * 2, 54, 54);
    zx.globalCompositeOperation = 'destination-in'; zx.drawImage(piezas, VW, 0, VW, VH, 0, 0, VW, VH);
    x.drawImage(zona, 0, 0);
    if (!k) return 0;
    x.globalAlpha = k; x.drawImage(noche, 0, 0); x.globalAlpha = 1;
    x.fillStyle = '#ffd36b';
    VENTANAS.forEach(function (v, i) { if (k > .25 + azar(i) * .7) x.fillRect(v[0], v[1], 6, 6); });
    if (k > .6) ESTRELLAS.forEach(function (e, i) {
      x.globalAlpha = (k - .6) * 2.5 * (azar(i + Math.floor(seg * 1.5 + i * .37)) > .25 ? 1 : .35);
      x.fillStyle = '#fff6d8'; x.fillRect(e[0], e[1], 4, 4);
    });
    x.globalAlpha = 1;
    return k;
  }

  function vapor(k) {
    for (var h = 0; h < 2; h++) for (var i = 0; i < 7; i++) {
      var v = (seg * .16 + i / 7 + h * .07) % 1, y = 330 - v * 84;
      var a = 88 + h * 24 + Math.sin(v * 7 + h * 2 + seg * .5) * (3 + v * 9);
      x.globalAlpha = Math.sin(v * Math.PI) * (.62 - k * .2); x.fillStyle = '#fff3e0';
      var t = v > .6 ? 6 : 9; x.fillRect(Math.round(a / 3) * 3, Math.round(y / 3) * 3, t, t);
    }
    x.globalAlpha = 1;
  }

  /* Las mismas nueve líneas del dibujo: se escriben de izquierda a derecha y suben */
  var FILAS = [249,262,276,289,302,315,327,341,354], ANCHO = [40,90,67,42,85,42,60,42,34], SX = 587, SW = 100;
  var codigo = [0,1,2,3,4,5,6,7,8], letra = ANCHO[8], espera = 1.2, siguiente = 0, ORDEN = [1,4,2,6,0,1,3,4,7,2,5,8];
  function escribir(dt) {
    if (espera > 0) { espera -= dt; return; }
    var u = codigo[8]; letra += dt * 58;
    if (letra >= ANCHO[u] + 6) { codigo.shift(); codigo.push(ORDEN[siguiente++ % ORDEN.length]); letra = 0; espera = .22; }
  }
  function monitor() {
    x.fillStyle = '#0f1a42'; x.fillRect(SX, 246, SW, 119);
    codigo.forEach(function (f, i) {
      var w = i < 8 ? SW : Math.min(SW, Math.floor(letra / 6) * 6 + 2);
      x.drawImage(foto, SX, FILAS[f], w, 9, SX, 249 + i * 13, w, 9);
    });
    if (letra < ANCHO[codigo[8]] + 6 && Math.floor(seg * 3) % 2) { x.fillStyle = '#ffc07a'; x.fillRect(SX + 4 + Math.min(92, Math.floor(letra / 6) * 6), 354, 5, 8); }
  }

  /* Párpados en celdas de 6 px, con los tonos de la piel de alrededor. d: 1 a medias, 2 cerrado */
  function celda(c, a, b, w, h) { x.fillStyle = c; x.fillRect(a, b, w, h); }
  function parpados(d) {
    var m = d === 1;
    celda('#b5603f', 270, 285, 44, 5);
    celda('#e08050', 270, 290, 50, m ? 6 : 13); celda('#ee9058', 282, 290, 24, m ? 6 : 13); if (!m) celda('#d9794c', 312, 303, 10, 6);
    if (m) celda('#15101f', 266, 296, 54, 5); else { celda('#15101f', 272, 304, 42, 5); celda('#3a1a22', 264, 300, 9, 5); celda('#3a1a22', 312, 301, 8, 5); }
    celda('#b5603f', 402, 299, 44, 5);
    celda('#e08050', 398, 304, 56, m ? 4 : 11); celda('#f09a60', 412, 304, 28, m ? 4 : 11);
    if (m) celda('#15101f', 398, 308, 58, 5); else { celda('#15101f', 402, 315, 46, 5); celda('#3a1a22', 394, 311, 9, 5); celda('#3a1a22', 447, 311, 9, 5); }
  }
  var pestaneo = 1.6, fase = 0;
  function ojos(dt) { pestaneo -= dt; if (pestaneo > 0) return 0; fase += dt; if (fase > .3) { fase = 0; pestaneo = azar(seg) > .75 ? .25 : 2.6 + azar(seg + 1) * 2.6; return 0; } return fase < .08 || fase > .22 ? 1 : 2; }

  function cuadro(dt) {
    var d = ojos(dt); escribir(dt);
    x.drawImage(foto, 0, 0, L, L);
    if (d) parpados(d);
    monitor(); var k = cielo();
    /* de noche la pantalla sigue encendida: se vuelve a dibujar encima */
    if (k) { monitor(); if (d) { parpados(d); x.globalAlpha = k * .46; x.fillStyle = '#17124a'; x.fillRect(264, 285, 58, 25); x.fillRect(394, 299, 62, 22); x.globalAlpha = 1; } }
    vapor(k);
    if (volver && lente) { var g = lente.getContext('2d'); g.imageSmoothingEnabled = false; g.drawImage(cv, 0, 0, 128, 128); }
  }

  function tic(ahora) {
    if (!activo) return;
    requestAnimationFrame(tic);
    var dt = (ahora - ultimo) / 1000; if (dt < .06) return;
    ultimo = ahora; dt = Math.min(dt, .12);
    seg += dt;
    if (volver) { /* al bajar, la ventana vuelve al atardecer: el título siguiente se lee sobre ese cielo */
      if (reloj) { var r = reloj < 18 ? reloj - dt * 30 : reloj + dt * 30; reloj = r <= 0 || r >= CICLO ? 0 : r; }
    } else reloj = (reloj + dt) % CICLO;
    cuadro(dt);
  }
  function revisar() {
    var debe = visible && !pausado && !quieto.matches && !document.hidden;
    cv.hidden = boton.hidden = quieto.matches;
    if (debe && !activo) { activo = true; ultimo = performance.now(); requestAnimationFrame(tic); } else if (!debe) activo = false;
  }

  window.portadaViva = {
    atardecer: function (si, c) { lente = c; if (si === volver) return; volver = si; if (si && !activo && reloj && noche) { reloj = 0; cuadro(0); } }
  };
  boton.addEventListener('click', function () {
    pausado = !pausado; boton.classList.toggle('quieta', pausado);
    boton.setAttribute('aria-label', pausado ? 'Seguir con la animación' : 'Pausar la animación'); revisar();
  });
  quieto.addEventListener('change', revisar); document.addEventListener('visibilitychange', revisar);
  piezas.onload = function () {
    function listo() {
      preparar(); cuadro(0); revisar();
      if ('IntersectionObserver' in window) new IntersectionObserver(function (e) { visible = e[e.length - 1].isIntersecting; revisar(); }).observe(cv.parentNode);
    }
    if (foto.complete && foto.naturalWidth) listo(); else foto.addEventListener('load', listo, { once: true });
  };
  piezas.src = '/assets/escritorio.png';
})();
