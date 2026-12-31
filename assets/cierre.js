/* Cierre de la portada: el reparto del boletín al amanecer y la conversación de noche. */
(function () {
  'use strict';
  var quieto = matchMedia('(prefers-reduced-motion: reduce)');
  var $ = function (s) { return document.querySelector(s); };
  function lim(n) { return Math.max(0, Math.min(1, n)); }
  function azar(n) { var v = Math.sin(n * 91.7) * 43758.5; return v - Math.floor(v); }
  function rgb(h) { return [1, 3, 5].map(function (i) { return parseInt(h.substr(i, 2), 16); }); }
  function mezcla(a, b, k) { a = rgb(a); b = rgb(b); return 'rgb(' + a.map(function (v, i) { return Math.round(v + (b[i] - v) * k); }) + ')'; }
  /* Un reloj por escena: sólo corre a la vista y mientras quede algo por mover */
  function escena(el, umbral, paso) {
    var visible = false, activo = false, antes = 0;
    function tic(t) {
      if (!activo) return; var dt = (t - antes) / 1000;
      if (dt > .055) { antes = t; if (paso(Math.min(dt, .12)) === false) { activo = false; return; } }
      requestAnimationFrame(tic);
    }
    function andar() { if (visible && !activo && !quieto.matches && !document.hidden) { activo = true; antes = performance.now(); requestAnimationFrame(tic); } }
    new IntersectionObserver(function (e) { visible = e[e.length - 1].isIntersecting; if (visible) andar(); else activo = false; }, { threshold: umbral }).observe(el);
    document.addEventListener('visibilitychange', function () { if (document.hidden) activo = false; else andar(); });
    return andar;
  }

  /* ---------- Boletín ---------- */
  (function () {
    var cv = $('#reparto'), c = cv.getContext('2d'), correo = $('#correo-portada'), H = 170, W, esc, ancho, PISO = 138;
    var yo = new Image(), x = -30, parada = 0, espera = 0, t = 0, luz = [0, 0, 0, 0], papel = null, invitado = false, fiesta = 0;
    var LOCAL = [['LUN', '#b4502a', '#ffd36b'], ['MIÉ', '#2c7a70', '#f6f1ff'], ['VIE', '#a8443f', '#ffc07a'], ['TÚ', '#5a539a', '#74dba6']];
    var LETRA = { L: '100100100100111', U: '101101101101111', N: '10011101101110011001', M: '1000111011101011000110001', I: '111010010010111', E: '111100110100111', V: '101101101101010', T: '111010010010010' };
    function r(color, a, b, w, h) { c.fillStyle = color; c.fillRect(Math.round(a), Math.round(b), Math.round(w), Math.round(h)); }
    function medir() {
      var w = cv.clientWidth; esc = w < 761 ? 2 : Math.max(3, Math.round(w / 480)); W = Math.ceil(w / esc);
      cv.width = W; cv.height = H; cv.style.height = H * esc + 'px'; ancho = Math.min(88, Math.floor((W - 10) / 4) - 4);
    }
    function lado(i) { var paso = W < 260 ? ancho + 4 : (W - 40) / 4; return W < 260 ? 6 + i * paso : 20 + i * paso + (paso - ancho) / 2; }
    function puerta(i) { return lado(i) + ancho * .76; }
    function letrero(s, a, b, f, color) {
      var p = 0; s.split('').forEach(function (l) {
        var tilde = l === 'É' || l === 'Ú', g = LETRA[l === 'É' ? 'E' : l === 'Ú' ? 'U' : l];
        var n = g.length / 5; for (var i = 0; i < g.length; i++) if (g[i] === '1') r(color, a + p + (i % n) * f, b + Math.floor(i / n) * f, f, f);
        if (tilde) r(color, a + p + f, b - f - 1, f, f); p += (n + 1) * f;
      });
    }
    function vitrina(i, a, b, w, h, k) {
      r('#0d0a26', a - 1, b - 1, w + 2, h + 2); r(mezcla('#1d1950', '#ffd98a', k), a, b, w, h);
      var o = mezcla('#120e30', '#6b2f1c', k), m = a + w / 2;
      if (i === 0) { r(o, a + 1, b + h - 4, w - 2, 1); for (var j = 0; j < 3; j++) { r(mezcla('#2a2163', '#c46a2b', k), a + 3 + j * (w - 8) / 2, b + h - 8, 5, 4); } }              /* panes */
      else if (i === 1) { r(o, m - 1, b + 4, 2, h - 8); r(o, m - 4, b + 3, 3, 4); r(o, m + 1, b + 3, 3, 4); r(o, m - 3, b + h - 5, 6, 2); }                                       /* llave de taller */
      else if (i === 2) { r(o, a + 2, b + 2, w - 4, 1); for (j = 0; j < 2; j++) { var q = a + 4 + j * (w / 2 - 1); r(mezcla('#2a2163', j ? '#2c7a70' : '#b4502a', k), q, b + 4, 7, 9); r(mezcla('#2a2163', j ? '#2c7a70' : '#b4502a', k), q - 1, b + 5, 9, 3); } } /* ropa */
      else if (k < .5) { r('#f6f1ff', m - 2, b + 4, 5, 2); r('#f6f1ff', m + 1, b + 6, 2, 3); r('#f6f1ff', m - 1, b + 9, 2, 2); r('#f6f1ff', m - 1, b + 13, 2, 2); }
      else { r('#a83a10', m - 5, b + 5, 4, 3); r('#a83a10', m + 1, b + 5, 4, 3); r('#a83a10', m - 4, b + 8, 8, 3); r('#a83a10', m - 2, b + 11, 4, 2); }
    }
    function local(i) {
      var a = lado(i), k = luz[i], w = ancho, alto = [66, 74, 62, 70][i], b = PISO - alto, osc = .58 * (1 - k), base = mezcla(LOCAL[i][1], '#17124a', osc), f = w > 60 ? 2 : 1;
      r('#0d0a26', a - 1, b - 5, w + 2, alto + 5); r(mezcla(LOCAL[i][1], '#17124a', osc + .12), a, b - 4, w, 4); r(base, a, b, w, alto);
      for (var y = b + 5; y < PISO; y += 7) r(mezcla(LOCAL[i][1], '#17124a', osc + .1), a, y, w, 1);
      var n = [12, 13, 11, 7][i] * f, ls = a + (w - n) / 2; r('#0d0a26', ls - 4, b + 4, n + 8, 5 * f + 7 + f); r(k > .5 ? '#1a1540' : '#15103c', ls - 3, b + 5, n + 6, 5 * f + 5 + f); letrero(LOCAL[i][0], ls, b + 7 + f, f, mezcla('#8f86c4', LOCAL[i][2], k));
      var ty = b + 5 * f + 17; for (var s = 0; s < w; s += 6) { r(mezcla(s / 6 % 2 ? '#f6f1ff' : LOCAL[i][2] === '#f6f1ff' ? '#1f5a53' : '#e8743b', '#17124a', osc), a + s, ty, Math.min(6, w - s), 6); r(mezcla(s / 6 % 2 ? '#d5cbee' : '#a84a1e', '#17124a', osc), a + s, ty + 6, Math.min(5, w - s), 2); }
      var vh = Math.min(22, PISO - ty - 18); vitrina(i, a + 4, ty + 11, w * .5, vh, k);
      var px = a + w * .64, pw = w * .26; r('#0d0a26', px - 1, ty + 10, pw + 2, PISO - ty - 10); r(mezcla('#241c56', '#ffc56e', k), px, ty + 11, pw, PISO - ty - 11); r(mezcla('#120e30', '#a84a1e', k), px + pw - 3, ty + 24, 1, 3);
      if (k > .1) { c.globalAlpha = k * .28; r('#ffd36b', a + 2, PISO + 1, w - 4, 5); r('#ffd36b', a + 8, PISO + 6, w - 16, 3); c.globalAlpha = 1; }
      if (k >= 1 || (i < 3 && k > 0)) { r('#0d0a26', px - 4, PISO - 5, 9, 6); r('#f6f1ff', px - 3, PISO - 4, 7, 4); r('#8f86c4', px - 2, PISO - 3, 4, 1); }
    }
    function dibujar() {
      var d = (luz[0] + luz[1] + luz[2]) / 3 * .8 + luz[3] * .2, i, y, HOR = 104;
      for (i = 0; i < 17; i++) { var q = i / 16, dia = q < .3 ? mezcla('#231c5c', '#7a3f96', q / .3) : q < .62 ? mezcla('#7a3f96', '#ff7a5c', (q - .3) / .32) : mezcla('#ff7a5c', '#ffd36b', (q - .62) / .38); r(dia, 0, i * 6, W, 6); c.globalAlpha = 1 - d; r(mezcla('#231c5c', '#4a3187', q), 0, i * 6, W, 6); c.globalAlpha = 1; }
      for (i = 0; i < 26; i++) { c.globalAlpha = lim(1 - d * 1.15) * (azar(i + Math.floor(t * 1.3 + i * .3)) > .2 ? .9 : .35); r('#fff6d8', azar(i) * W, 4 + azar(i + 40) * 56, 1, 1); } c.globalAlpha = 1;
      var sx = W * .5, sy = 116 - lim(d * 1.2) * 56; for (y = -11; y <= 11; y++) { var m = Math.floor(Math.sqrt(125 - y * y > 0 ? 125 - y * y : 0)); if (sy + y < HOR && m) r('#ffe88a', sx - m, sy + y, m * 2, 1); }
      for (i = 0; i < W; i += 2) { var h = 26 + Math.sin(i * .021 + 1) * 11 + Math.sin(i * .053) * 5; h = Math.round(h / 2) * 2; r(mezcla('#38246f', '#a8508f', d), i, HOR - h, 2, h + 34); h = Math.round((12 + Math.sin(i * .034 + 4) * 7 + Math.sin(i * .09) * 2) / 2) * 2; r(mezcla('#2a1c5c', '#6b377f', d), i, HOR - h, 2, h + 34); }
      for (i = 0; i < 4; i++) local(i);
      r('#0d0a26', 0, PISO, W, 1); r(mezcla('#3a3480', '#8a7bb8', d), 0, PISO + 1, W, 4); c.globalAlpha = 1;
      for (i = 0; i < 4; i++) if (luz[i] > .1) { c.globalAlpha = luz[i] * .4; r('#ffd36b', lado(i) + 2, PISO + 1, ancho - 4, 4); c.globalAlpha = 1; }
      r('#0d0a26', 0, PISO + 5, W, 1); r(mezcla('#1d1950', '#3d2f6e', d), 0, PISO + 6, W, H); for (i = 6; i < W; i += 28) r(mezcla('#4b4585', '#ffc07a', d), i, PISO + 21, 13, 2);
      if (papel) { var p = papel.p; r('#0d0a26', papel.a + (papel.b - papel.a) * p - 3, PISO - 6 - Math.sin(p * Math.PI) * 20, 7, 5); r('#f6f1ff', papel.a + (papel.b - papel.a) * p - 2, PISO - 5 - Math.sin(p * Math.PI) * 20, 5, 3); }
      if (yo.complete && yo.naturalWidth) {
        var anda = espera <= 0 && parada < 4 && !(parada === 3 && x >= meta(3)), f = fiesta > 0 ? 2 : anda ? 0 : 3, cu = fiesta > 0 ? Math.floor(t * 9) % 7 : anda ? Math.floor(t * 13) % 9 : 0;
        c.globalAlpha = .35; r('#0d0a26', x - 11, PISO + 18, 22, 2); c.globalAlpha = 1; c.imageSmoothingEnabled = false;
        c.drawImage(yo, cu * 64, f * 64, 64, 64, Math.round(x) - 32, PISO - 42, 64, 64);
      }
    }
    function meta(i) { return i === 3 ? lado(3) - (W < 260 ? 2 : 12) : puerta(i) - 16; }
    function lanzar(i) { papel = { a: x + 8, b: puerta(i), p: 0, i: i }; espera = .75; }
    function paso(dt) {
      t += dt; var i, sigue = false;
      if (papel) { papel.p += dt * 2.2; if (papel.p >= 1) { luz[papel.i] = Math.max(luz[papel.i], .05); if (papel.i === 3) fiesta = 1.6; papel = null; } sigue = true; }
      for (i = 0; i < 4; i++) if (luz[i] > 0 && luz[i] < 1) { luz[i] = Math.min(1, luz[i] + dt * 1.8); sigue = true; }
      if (fiesta > 0) { fiesta -= dt; sigue = true; }
      if (espera > 0) { espera -= dt; sigue = true; }
      else if (parada < 4) {
        var m = meta(parada), v = (W < 260 ? 34 : 74) * dt; if (x < m) { x = Math.min(m, x + v); sigue = true; }
        else if (parada < 3) { lanzar(parada); parada++; sigue = true; }
        else if (invitado) { lanzar(3); parada = 4; sigue = true; }
      }
      dibujar(); return sigue;
    }
    medir(); var andar = escena(cv, .4, paso);
    function fijo() { if (quieto.matches) { luz = [1, 1, 1, invitado ? 1 : 0]; parada = invitado ? 4 : 3; x = meta(3); } dibujar(); }
    yo.onload = fijo; yo.src = '/assets/yo-camina.png'; fijo();
    addEventListener('resize', function () { var antes = W; medir(); if (antes !== W) x = parada > 2 ? meta(3) : x * W / antes; fijo(); });
    /* El cuarto local es de quien lee: se enciende cuando deja un correo válido */
    correo.addEventListener('input', function () { if (!invitado && correo.value.indexOf('.') > 0 && correo.validity.valid) { invitado = true; if (quieto.matches) fijo(); else andar(); } });
  })();

  /* ---------- Escríbeme ---------- */
  (function () {
    var cv = $('#noche'), c = cv.getContext('2d'), area = $('#mensaje'), enviar = $('#enviar'), ideas = $('.ideas'), tira = new Image(), W = 355, H = 354;
    var cuadro = 0, meta = 0, reloj = 0, t = 0, trabaja = 12, tecla = 0;
    var ESTRELLAS = [[34, 13], [66, 22], [112, 10], [142, 30], [48, 42], [96, 47], [26, 60], [120, 58], [72, 70]], LUCES = [[62, 134], [71, 139], [84, 137], [100, 134], [108, 140], [93, 141]];
    function dibujar() {
      c.drawImage(tira, cuadro * W, 0, W, H, 0, 0, W, H);
      ESTRELLAS.forEach(function (e, i) { c.globalAlpha = azar(i + Math.floor(t * 1.4 + i * .4)) > .25 ? .95 : .35; c.fillStyle = '#fff6d8'; c.fillRect(e[0], e[1], 2, 2); });
      c.globalAlpha = 1; c.fillStyle = '#ffd36b'; LUCES.forEach(function (e) { c.fillRect(e[0], e[1], 2, 2); });
      /* los dedos: la mano sube y baja un par de píxeles */
      if (cuadro < 3 && tecla) c.drawImage(tira, cuadro * W + 146, 312, 66, 40, 146, 312 - tecla, 66, 40);
    }
    function paso(dt) {
      t += dt; reloj += dt;
      if (cuadro !== meta) { if (reloj > .1) { reloj = 0; cuadro += meta > cuadro ? 1 : -1; } dibujar(); return true; }
      if (meta === 0 && trabaja > 0) { trabaja -= dt; tecla = Math.floor(t * 9) % 3 === 0 ? 2 : 0; dibujar(); return true; }
      tecla = 0; dibujar(); return false;
    }
    var andar = escena(cv.parentNode, .3, paso);
    function escrito() {
      var s = area.value.trim(); meta = !s ? 0 : s.length < 20 ? 4 : 9; if (!s) trabaja = 8;
      enviar.href = 'mailto:claudioesteffan@gmail.com' + (s ? '?subject=' + encodeURIComponent('Lo que me quita tiempo') + '&body=' + encodeURIComponent('Hola Claudio:\r\n\r\n' + s + '\r\n') : '');
      enviar.textContent = s ? 'Enviar por mi correo' : 'Escribirme por correo';
      if (quieto.matches) { cuadro = meta; if (tira.naturalWidth) dibujar(); } else andar();
    }
    area.addEventListener('input', escrito); ideas.hidden = false;
    ideas.addEventListener('click', function (e) { var b = e.target.closest('button'); if (!b) return; area.value = b.dataset.texto; escrito(); area.focus({ preventScroll: true }); });
    tira.onload = function () { cv.hidden = false; dibujar(); escrito(); };
    /* la tira de cuadros se pide recién al acercarse */
    var io = new IntersectionObserver(function (e) { if (e[0].isIntersecting) { io.disconnect(); tira.src = '/assets/yo-noche.webp'; } }, { rootMargin: '900px' }); io.observe(cv.parentNode);
  })();
})();
