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

  var cab = $('.diario .cabezal'), fe = /(\d{4})-(\d\d)-(\d\d)/.exec(($('.diario a') || {}).href || '');
  if (cab && fe) { var s = document.createElement('span'); s.textContent = new Date(+fe[1], fe[2] - 1, +fe[3]).toLocaleDateString('es-CL', { day: 'numeric', month: 'long' }); cab.appendChild(s); }

  /* ---------- Boletín ---------- */
  (function () {
    var cv = $('#reparto'); if (!cv) return;
    var c = cv.getContext('2d'), correo = $('#correo-portada, #correo-arriba'), H = 184, W, esc, ancho, PISO = 152;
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
        if (tilde) { r(color, a + p + f, b - f - 1, f, f); r(color, a + p + 2 * f, b - 2 * f - 1, f, f); } p += (n + 1) * f;
      });
    }
    /* Dibujos de las vitrinas, un carácter por píxel */
    var DIB = {
      pan: ['.ooooooo.', 'ohohohoho', 'ooooooooo', '.sssssss.'],
      llave: ['oo...oo', 'oo...oo', 'ooo.ooo', '.ooooo.', '..oho..', '..oho..', '..oho..', '.ooooo.', '.oo.oo.', '.ooooo.'],
      polera: ['oo...oo', 'ooohooo', 'ooooooo', '..ooo..', '..ooo..', '..sss..'],
      duda: ['.ooo.', 'oo.oo', '...oo', '..oo.', '..o..', '.....', '..o..'],
      corazon: ['.oo.oo.', 'ohoooooo'.slice(0, 7), 'ooooooo', '.ooooo.', '..ooo..', '...o...']
    };
    function pinta(n, a, b, f, o, h, s) { DIB[n].forEach(function (l, y) { for (var i = 0; i < l.length; i++) if (l[i] !== '.') r(l[i] === 'o' ? o : l[i] === 'h' ? h : s, a + i * f, b + y * f, f, f); }); }
    function vitrina(i, a, b, w, h, k) {
      a = Math.round(a); w = Math.round(w);
      r('#0d0a26', a - 1, b - 1, w + 2, h + 2); r(mezcla('#1d1950', '#ffd98a', k), a, b, w, h);
      var f = w > 38 ? 2 : 1, m = a + Math.round(w / 2), v = function (c) { return mezcla('#2f2769', c, k); };
      if (i === 0) {
        r(v('#8a4a22'), a, b + h - 5, w, 2); r(v('#8a4a22'), a, b + 9, w, 1);
        pinta('pan', a + 2, b + h - 5 - 4 * f, f, v('#c9702c'), v('#f2b05e'), v('#8f4a1c')); pinta('pan', a + w - 2 - 9 * f, b + h - 5 - 4 * f, f, v('#c9702c'), v('#f2b05e'), v('#8f4a1c'));
        for (var j = 0; j < (f > 1 ? 4 : 2); j++) r(v('#c9702c'), a + 4 + j * 10, b + 6, 6, 3);
      } else if (i === 1) { pinta('llave', m - 7, b + 3, 2, v('#5d6b8f'), v('#c9d4ea'), v('#3b4668')); }
      else if (i === 2) {
        r(v('#8a4a22'), a + 1, b + 3, w - 2, 1); var g = f > 1 ? 14 : 7, y = b + (f > 1 ? 7 : 8);
        [[m - g - 2, '#b4502a', '#f2a05e', '#8a3a1c'], [m + 2, '#2c7a70', '#74dba6', '#1f5a53']].forEach(function (p) { r(v('#8a4a22'), p[0] + g / 2, b + 4, 1, y - b - 4 + f); pinta('polera', p[0], y, f, v(p[1]), v(p[2]), v(p[3])); });
      } else if (k < .5) pinta('duda', m - 5, b + 6, 2, '#f6f1ff', '#f6f1ff', '#f6f1ff');
      else pinta('corazon', m - 7, b + 7, 2, '#c93a2e', '#ff9a7a', '#c93a2e');
      if (k > .5) { c.globalAlpha = .35; for (j = 0; j < 7; j++) r('#ffffff', a + w - 9 + j, b + 7 - j, 2, 1); c.globalAlpha = 1; }
    }
    function local(i) {
      var a = Math.round(lado(i)), k = luz[i], w = ancho, alto = [92, 104, 88, 98][i], b = PISO - alto, osc = .58 * (1 - k), f = w > 60 ? 2 : 1;
      var col = function (h, m) { return mezcla(h, '#17124a', osc + (m || 0)); }, blanco = LOCAL[i][2] === '#f6f1ff', toldo = blanco ? '#1f5a53' : '#e8743b';
      r('#0d0a26', a - 3, b - 6, w + 6, 7); r(col(mezclaHex(LOCAL[i][1], '#ffffff', .22)), a - 2, b - 5, w + 4, 4);
      r('#0d0a26', a - 1, b, w + 2, alto); r(col(LOCAL[i][1]), a, b, w, alto); r(col(LOCAL[i][1], .28), a, b, w, 2);
      for (var y = b + 7, n = 0; y < PISO - 7; y += 7, n++) { r(col(LOCAL[i][1], .1), a, y, w, 1); for (var q = n % 2 ? 5 : 12; q < w; q += 14) r(col(LOCAL[i][1], .1), a + q, y - 6, 1, 6); }
      r(col(LOCAL[i][1], .4), a, PISO - 7, w, 7);
      var lw = [12, 13, 11, 7][i] * f, ls = a + Math.round((w - lw) / 2);
      r('#0d0a26', ls - 5, b + 4, lw + 10, 7 * f + 7); r('#1a1540', ls - 4, b + 5, lw + 8, 7 * f + 5); letrero(LOCAL[i][0], ls, b + 7 + 2 * f, f, mezcla('#8f86c4', LOCAL[i][2], k));
      var ty = b + 7 * f + 15, vy = ty + 13, vh = Math.min(28, PISO - 11 - vy);
      vitrina(i, a + 5, vy, w * .5, vh, k);
      var px = a + Math.round(w * .65), pw = Math.round(w * .27), py = PISO - 46;
      r('#0d0a26', px - 1, py - 1, pw + 2, 47); r(col(mezclaHex(LOCAL[i][1], '#3a1c10', .55)), px, py, pw, 46);
      r('#0d0a26', px + 2, py + 11, pw - 4, 18); r(mezcla('#241c56', '#ffd98a', k), px + 3, py + 12, pw - 6, 16); r(col('#ffd36b'), px + pw - 3, py + 32, 1, 3);
      r('#0d0a26', a - 3, ty - 1, w + 6, 11);
      for (var s = 0; s < w + 4; s += 6) { var cl = s / 6 % 2, u = Math.min(6, w + 4 - s); r(col(cl ? '#f6f1ff' : toldo), a - 2 + s, ty, u, 7); r(col(cl ? '#cfc4ea' : toldo, cl ? 0 : .22), a - 2 + s, ty + 7, Math.max(1, u - 1), 2); }
      if (k > 0) { var dx = px - 5; r('#0d0a26', dx - 1, PISO - 6, 12, 7); r('#f6f1ff', dx, PISO - 5, 10, 5); r('#c93a2e', dx + 1, PISO - 4, 3, 1); r('#8f86c4', dx + 1, PISO - 2, 7, 1); r('#8f86c4', dx + 5, PISO - 4, 4, 1); }
    }
    function mezclaHex(a, b, k) { a = rgb(a); b = rgb(b); return '#' + a.map(function (v, i) { return ('0' + Math.round(v + (b[i] - v) * k).toString(16)).slice(-2); }).join(''); }
    function farol(x, d) {
      r('#0d0a26', x - 1, PISO - 62, 3, 62); r('#0d0a26', x - 3, PISO - 3, 7, 3); r('#0d0a26', x - 5, PISO - 66, 11, 4); r(mezcla('#ffe88a', '#c9b7d8', d), x - 3, PISO - 62, 7, 4);
      if (d < 1) { c.globalAlpha = (1 - d) * .13; for (var j = 0; j < 5; j++) r('#ffe88a', x - 5 - j * 3, PISO - 58 + j * 12, 11 + j * 6, 12); c.globalAlpha = 1; }
    }
    function cactus(x, d) { var o = mezcla('#1d3a52', '#3f8a5c', d), l = mezcla('#2a4f66', '#74c98a', d); r('#0d0a26', x - 3, PISO - 25, 7, 25); r(o, x - 2, PISO - 24, 5, 24); r(l, x - 1, PISO - 23, 1, 22); r('#0d0a26', x - 9, PISO - 18, 5, 9); r(o, x - 8, PISO - 17, 3, 7); r('#0d0a26', x - 6, PISO - 12, 5, 5); r(o, x - 7, PISO - 11, 6, 3); r('#0d0a26', x + 4, PISO - 21, 5, 9); r(o, x + 5, PISO - 20, 3, 7); r(o, x + 2, PISO - 14, 5, 3); }
    function dibujar() {
      var d = (luz[0] + luz[1] + luz[2]) / 3 * .8 + luz[3] * .2, i, y, HOR = 118;
      var franja = function (n) { var q = Math.min(1, n / 19), dia = q < .3 ? mezclaHex('#231c5c', '#7a3f96', q / .3) : q < .62 ? mezclaHex('#7a3f96', '#ff7a5c', (q - .3) / .32) : mezclaHex('#ff7a5c', '#ffd36b', (q - .62) / .38); return mezcla(mezclaHex('#231c5c', '#4a3187', q), dia, d); };
      for (i = 0; i < 20; i++) { r(franja(i), 0, i * 6, W, 6); c.fillStyle = franja(i + 1); for (var u = 0; u < W; u += 2) { c.fillRect(u, i * 6 + 5, 1, 1); if (u % 4 === 0) c.fillRect(u + 1, i * 6 + 3, 1, 1); } }
      for (i = 0; i < 26; i++) { c.globalAlpha = lim(1 - d * 1.15) * (azar(i + Math.floor(t * 1.3 + i * .3)) > .2 ? .9 : .35); r('#fff6d8', azar(i) * W, 4 + azar(i + 40) * 56, 1, 1); } c.globalAlpha = 1;
      var sx = W * .5, sy = 134 - lim(d * 1.15) * 88; for (y = -11; y <= 11; y++) { var m = Math.floor(Math.sqrt(125 - y * y > 0 ? 125 - y * y : 0)); if (sy + y < HOR && m) r('#ffe88a', sx - m, sy + y, m * 2, 1); }
      [[.06, 34, 34], [.3, 22, 26], [.57, 30, 40], [.84, 18, 30]].forEach(function (n) { var z = Math.round(n[0] * W + t * 1.2); r(mezcla('#3a2c78', '#ffb08a', d), z, n[1], n[2], 2); r(mezcla('#3a2c78', '#ffb08a', d), z + 6, n[1] - 2, n[2] * .5, 2); r(mezcla('#33276c', '#e0708a', d), z + 4, n[1] + 2, n[2] * .7, 1); });
      for (i = 0; i < W; i += 2) { var h = 26 + Math.sin(i * .021 + 1) * 11 + Math.sin(i * .053) * 5; h = Math.round(h / 2) * 2; r(mezcla('#38246f', '#a8508f', d), i, HOR - h, 2, h + 34); h = Math.round((12 + Math.sin(i * .034 + 4) * 7 + Math.sin(i * .09) * 2) / 2) * 2; r(mezcla('#2a1c5c', '#6b377f', d), i, HOR - h, 2, h + 34); }
      if (W >= 260) { [0, 1, 2].forEach(function (j) { var z = Math.round((lado(j) + ancho + lado(j + 1)) / 2); if (j === 1) cactus(z, d); else farol(z, d); }); }
      for (i = 0; i < 4; i++) local(i);
      r('#0d0a26', 0, PISO, W, 1); r(mezcla('#3a3480', '#8a7bb8', d), 0, PISO + 1, W, 4); c.globalAlpha = 1;
      for (i = 0; i < 4; i++) if (luz[i] > .1) { c.globalAlpha = luz[i] * .4; r('#ffd36b', lado(i) + 2, PISO + 1, ancho - 4, 4); c.globalAlpha = 1; }
      r('#0d0a26', 0, PISO + 5, W, 1); r(mezcla('#1d1950', '#3d2f6e', d), 0, PISO + 6, W, H); for (i = 6; i < W; i += 28) r(mezcla('#4b4585', '#ffc07a', d), i, PISO + 21, 13, 2);
      if (papel) { var p = papel.p; r('#0d0a26', papel.a + (papel.b - papel.a) * p - 3, PISO - 6 - Math.sin(p * Math.PI) * 20, 7, 5); r('#f6f1ff', papel.a + (papel.b - papel.a) * p - 2, PISO - 5 - Math.sin(p * Math.PI) * 20, 5, 3); }
      if (yo.complete && yo.naturalWidth) {
        var anda = !quieto.matches && espera <= 0 && parada < 4 && !(parada === 3 && x >= meta(3)), f = fiesta > 0 ? 2 : anda ? 0 : 3, cu = fiesta > 0 ? Math.floor(t * 9) % 7 : anda ? Math.floor(t * 13) % 9 : 0;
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

  /* ---------- Videos: la sala de cine ---------- */
  (function () {
    var cv = $('#butacas'); if (!cv) return;
    var c = cv.getContext('2d'), yo = new Image(), espalda = document.createElement('canvas'), H = 84, W, x = -30, t = 0, baja = 0, asiento, PASO = 26;
    function r(color, a, b, w, h) { c.fillStyle = color; c.fillRect(Math.round(a), Math.round(b), Math.round(w), Math.round(h)); }
    function medir() {
      var w = cv.clientWidth, esc = w < 761 ? 2 : Math.max(3, Math.round(w / 480));
      W = Math.ceil(w / esc); cv.width = W; cv.height = H; cv.style.height = H * esc + 'px';
      asiento = Math.round(W * (w < 901 ? .5 : .68) / PASO) * PASO + 13;
    }
    function butaca(a, b, luz) {
      r('#0d0a26', a + 1, b, 22, 30); r(mezcla('#5c1f38', '#c9484a', luz), a + 2, b + 1, 20, 29);
      r(mezcla('#8a2f48', '#ff8a6a', luz), a + 3, b + 1, 18, 2); r(mezcla('#3f1530', '#8f2f45', luz), a + 11, b + 6, 2, 20);
      r('#0d0a26', a - 2, b + 13, 5, 17); r(mezcla('#4a3a2c', '#c98a4a', luz), a - 1, b + 14, 3, 2);
    }
    function dibujar() {
      var foco = W * (asiento > W * .6 ? .7 : .5), brillo = .72 + azar(Math.floor(t * 5)) * .1, i, a;
      c.clearRect(0, 0, W, H);
      /* la luz de la pantalla cae sobre el piso */
      r('#0f0b2b', 0, 34, W, H);
      for (i = 0; i < 10; i++) { a = W * (.42 - i * .034); c.globalAlpha = .075; r('#8f7bf0', foco - a, 34, a * 2, 50); } c.globalAlpha = 1;
      var fila = function (y, des, tenue) { for (a = -des; a < W + PASO; a += PASO) butaca(a, y, lim(1 - Math.abs(a + 12 - foco) / (W * .5)) * brillo * tenue); };
      fila(34, 13, .6);
      if (yo.complete && yo.naturalWidth) {
        var anda = x < asiento, cu = anda ? Math.floor(t * 13) % 9 : 0; c.imageSmoothingEnabled = false;
        c.drawImage(anda ? yo : espalda, anda ? cu * 64 : 0, 0, 64, 64, Math.round(x) - 32, 8 + Math.round(baja * 13), 64, 64);
      }
      fila(56, 0, .95);
    }
    /* Sentado mira la pantalla: el mismo personaje de frente, con el pelo tapando la cara */
    function volver() {
      espalda.width = espalda.height = 64; var e = espalda.getContext('2d'); e.imageSmoothingEnabled = false;
      e.drawImage(yo, 0, 192, 64, 64, 0, 0, 64, 64);
      [[21, 0, 22], [26, 0, 22], [30, 1, 20], [33, 4, 14]].forEach(function (h) { e.drawImage(yo, 21 + h[1], 192 + 16, h[2], 5, 21 + h[1], h[0], h[2], h[0] === 33 ? 2 : 5); });
    }
    function paso(dt) {
      t += dt; if (x < asiento) x = Math.min(asiento, x + (W < 260 ? 40 : 84) * dt); else if (baja < 1) baja = Math.min(1, baja + dt * 3.2);
      dibujar(); return x < asiento || baja < 1 || t < 40;
    }
    function fijo() { if (quieto.matches) { x = asiento; baja = 1; } dibujar(); }
    medir(); escena(cv, .3, paso); yo.onload = function () { volver(); fijo(); }; yo.src = '/assets/yo-camina.png'; fijo();
    addEventListener('resize', function () { var antes = W; medir(); if (antes !== W && x > 0) x = baja ? asiento : Math.min(asiento, x * W / antes); fijo(); });
  })();

  /* ---------- Escríbeme ---------- */
  (function () {
    var cv = $('#noche'); if (!cv) return;
    var c = cv.getContext('2d'), area = $('#mensaje'), enviar = $('#enviar'), ideas = $('.ideas'), tira = new Image(), W = 355, H = 354;
    var cuadro = 0, meta = 0, reloj = 0, t = 0, trabaja = 12, tecla = 0;
    var ESTRELLAS = [[34, 8], [66, 22], [124, 9], [52, 36], [30, 62], [72, 47], [84, 74], [40, 88], [112, 23]], LUCES = [[63, 134], [67, 140], [94, 135], [98, 142], [63, 146], [80, 146], [108, 146]];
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
      ideas.querySelectorAll('button').forEach(function (b) { b.setAttribute('aria-pressed', b.dataset.texto === s); });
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
