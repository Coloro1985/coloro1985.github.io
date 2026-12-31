/* Portada: el retrato es una grilla de 128 x 128. Se lee una vez y se reparte en detalles, acercamiento y taller. */
(function () {
  'use strict';
  var raiz = document.documentElement;
  var quieto = matchMedia('(prefers-reduced-motion: reduce)');
  var $ = function (s, d) { return (d || document).querySelector(s); };
  var $$ = function (s, d) { return [].slice.call((d || document).querySelectorAll(s)); };
  var lim = function (n) { return Math.max(0, Math.min(1, n)); };
  function lienzo(w, h) { var c = document.createElement('canvas'); c.width = w; c.height = h; return c; }
  function cargada(img, fn) { if (img.complete && img.naturalWidth) fn(); else img.addEventListener('load', fn, { once: true }); }
  raiz.classList.add('js');
  if (!quieto.matches) raiz.classList.add('anim');

  /* Un solo escucha de scroll para todo lo que depende de la posición */
  var tareas = [], pedido = false;
  function correr() { pedido = false; tareas.forEach(function (f) { f(); }); }
  function pedir() { if (!pedido) { pedido = true; requestAnimationFrame(correr); } }
  addEventListener('scroll', pedir, { passive: true });
  addEventListener('resize', pedir);

  /* Detalles del retrato, a píxel limpio */
  var foto = $('#retrato img'), grilla = lienzo(128, 128);
  cargada(foto, function () {
    var g = grilla.getContext('2d'); g.imageSmoothingEnabled = false;
    g.drawImage(foto, 0, 0, 128, 128);
    $$('canvas[data-celda]').forEach(function (c) {
      var a = c.dataset.celda.split(',').map(Number);
      c.width = a[2]; c.height = a[3];
      c.getContext('2d').drawImage(grilla, a[0], a[1], a[2], a[3], 0, 0, a[2], a[3]);
    });
    acercar();
  });

  /* Entrar por la ventana del retrato: sólo con espacio y movimiento permitido */
  function acercar() {
    var pista = $('.entrada'), escena = $('.ts-portrait'), marco = $('#retrato'), lente = $('.lente'), c = $('.lente canvas');
    c.width = c.height = 128; c.getContext('2d').drawImage(grilla, 0, 0);
    var cabe = matchMedia('(min-width: 1001px) and (min-height: 640px)');
    var A = 1.1; /* recorrido fijado, en altos de escena */
    function modo() { raiz.classList.toggle('empuje', cabe.matches && !quieto.matches); lente.classList.add('lista'); }
    function mover() {
      if (!raiz.classList.contains('empuje')) return;
      var W = escena.clientWidth, H = escena.clientHeight, w0 = marco.offsetWidth;
      var p = lim((escena.offsetTop) / (H * A));
      lente.style.visibility = p > 0 ? 'visible' : 'hidden';
      if (window.portadaViva) window.portadaViva.atardecer(p > 0, c);
      if (!p) return;
      var q = lim(p / .52), e = q * q * (3 - 2 * q);
      /* escala de portada (cover) y su encuadre, igual que object-position 62% 30% */
      var s0 = Math.max(w0, H) / 128, x0 = (w0 - 128 * s0) * .62, y0 = (H - 128 * s0) * .3;
      var s1 = Math.max(W / 33, H / 21), x1 = -5 * s1, y1 = -22 * s1;
      var s = s0 * Math.pow(s1 / s0, e), k = (s - s0) / (s1 - s0);
      c.style.transform = 'translate(' + (x0 + (x1 - x0) * k) + 'px,' + (y0 + (y1 - y0) * k) + 'px) scale(' + s + ')';
      lente.style.clipPath = 'inset(0 ' + (W - w0) * (1 - e) + 'px 0 0)';
    }
    cabe.addEventListener('change', function () { modo(); pedir(); });
    quieto.addEventListener('change', function () { modo(); pedir(); });
    /* con teclado, volver a un enlace tapado lo destapa */
    escena.addEventListener('focusin', function () { if (escena.offsetTop > 4) scrollTo(0, 0); });
    modo(); tareas.push(mover); pedir();
  }

  /* Del papel a la app, píxel por píxel. Va y vuelve con el scroll */
  $$('.cambio').forEach(function (caja) {
    var im = $$('img', caja), c = $('canvas', caja), x = c.getContext('2d'), N = 24, orden = [], antes = -1;
    if (quieto.matches) return;
    for (var i = 0; i < N * N; i++) { var v = Math.sin((i + 1) * 91.7) * 43758.5; orden.push(((v - Math.floor(v)) * .55 + (1 - Math.floor(i / N) / N) * .45)); }
    c.width = c.height = N;
    var capa = im.map(function () { return lienzo(N, N); });
    im.forEach(function (m, j) { m.loading = 'eager'; cargada(m, function () { capa[j].getContext('2d').drawImage(m, Math.floor((N - m.naturalWidth) / 2), N - m.naturalHeight); antes = -1; pedir(); }); });
    tareas.push(function () {
      var r = caja.getBoundingClientRect(), p = lim((innerHeight * .82 - r.top) / (innerHeight * .5));
      if (p === antes || r.bottom < -200 || r.top > innerHeight + 200) return; antes = p;
      x.clearRect(0, 0, N, N);
      for (var i = 0; i < N * N; i++) { var cx = i % N, cy = Math.floor(i / N); x.drawImage(capa[p > orden[i] ? 1 : 0], cx, cy, 1, 1, cx, cy, 1, 1); }
    });
  });

  /* Grammar Quest: vuelve el color, personaje por personaje */
  var elenco = $('.elenco'), figuras = $$('.elenco i');
  if (!quieto.matches) tareas.push(function () {
    var r = elenco.getBoundingClientRect(), p = lim((innerHeight * .9 - r.top) / (innerHeight * .55));
    figuras.forEach(function (f, i) { f.classList.toggle('color', p > (i + .5) / (figuras.length + .5)); });
  });

  /* Retrato y foto: mismo gesto */
  var corte = $('#corte');
  corte.addEventListener('input', function () { $('.comparar').style.setProperty('--corte', corte.value + '%'); });

  /* Festejo al final */
  var fin = $('.festejo');
  if (!quieto.matches && 'IntersectionObserver' in window) new IntersectionObserver(function (e) { fin.classList.toggle('va', e[0].isIntersecting); }).observe(fin);

  /* El taller */
  (function () {
    var cv = $('#c-escena'), ctx = cv.getContext('2d'), lis = $$('.pasos li'), H = 168, W, esc, BANDA = 112, PISO = 162;
    var yo = new Image(), iconos = $$('.pasos img'), paso = 0, t = 0, x = -30, caja = -40, dir = 1, visible = false, corriendo = false, ultimo = 0, hasta = 0;
    var CAJA = ['#c9c1ee', '#ffd36b', '#8fc7ff', '#ff8f8a', '#74dba6', '#ffa64d'];
    yo.src = '/assets/yo-camina.png';
    function r(c, a, b, w, h) { ctx.fillStyle = c; ctx.fillRect(Math.round(a), Math.round(b), Math.round(w), Math.round(h)); }
    function azar(n) { var v = Math.sin(n * 91.7) * 43758.5; return v - Math.floor(v); }
    function centro(i) { return (i + .5) * W / 5; }
    function medir() {
      esc = cv.clientWidth < 1001 ? 2 : Math.max(3, Math.round(cv.clientWidth / 480));
      W = Math.ceil(cv.clientWidth / esc); cv.width = W; cv.height = H; cv.style.height = H * esc + 'px';
    }
    function ventana(vx, vy, vw, vh) {
      r('#0d0a26', vx - 3, vy - 3, vw + 6, vh + 6); r('#4a2a3c', vx - 2, vy - 2, vw + 4, vh + 4);
      ['#ff7a5c', '#ff8f55', '#ffa64d', '#ffb94f', '#ffd36b', '#ffb94f'].forEach(function (c, i) { r(c, vx, vy + i * vh / 6, vw, vh / 6 + 1); });
      for (var a = -8; a <= 8; a++) for (var b = -8; b <= 8; b++) if (a * a + b * b <= 68) r('#fff08f', vx + vw * .3 + a, vy + vh * .5 + b, 1, 1);
      for (a = 0; a < vw; a++) {
        var h = vh * .3 + Math.sin(a * .11) * 5 + Math.sin(a * .31) * 2; r('#b9559b', vx + a, vy + vh - h, 1, h);
        h = vh * .13 + Math.floor(azar(Math.floor(a / 6)) * 8); r('#5b2f86', vx + a, vy + vh - h, 1, h);
      }
      for (b = 5; b < vh; b += 7) r('#4a2a3c', vx, vy + b, vw, 1);
    }
    function pantalla(px, py, pw, ph) {
      r('#0d0a26', px - 3, py - 3, pw + 6, ph + 6); r('#4b4585', px - 2, py - 2, pw + 4, ph + 4); r('#0c1a2c', px, py, pw, ph);
      var ic = iconos[paso], zona = 54, i;
      if (ic.complete && ic.naturalWidth) { var f = ic.naturalHeight > 20 ? 2 : 3, w = ic.naturalWidth * f, h = ic.naturalHeight * f; ctx.imageSmoothingEnabled = false; ctx.drawImage(ic, Math.round(px + zona / 2 - w / 2 + 2), Math.round(py + ph / 2 - h / 2), w, h); }
      for (i = 0; i < 7; i++) {
        var n = i + Math.floor(t / 4), sang = Math.floor(azar(n) * 3) * 5, lar = 10 + azar(n + 7) * (pw - zona - 34);
        if (pw > 90) r(azar(n + 3) > .7 ? '#ffa64d' : '#6fb7d8', px + zona + 6 + sang, py + 5 + i * 7, lar, 2);
      }
    }
    function maquina(i) {
      var chica = W < 260, w = chica ? 28 : 44, a = Math.round(centro(i) - w / 2), y = BANDA - 42, on = i === paso && Math.abs(caja - centro(i)) < 3;
      var temblor = on && hasta > ultimo && t % 2 ? 1 : 0; y += temblor;
      r('#0d0a26', a - 1, y - 1, w + 2, 43 - temblor); r(i === paso ? '#e8743b' : '#5a539a', a, y, w, 42 - temblor); r(i === paso ? '#ffa64d' : '#7a72bd', a, y, w, 4);
      r(i === paso ? '#a84a1e' : '#443e80', a + w - 5, y + 4, 5, 38);
      r('#0d0a26', a + w / 2 - 3, y - 7, 6, 6); r(on ? '#fff08f' : (i < paso ? '#74dba6' : '#7a3355'), a + w / 2 - 2, y - 6, 4, 5);
      r('#0d0a26', a + 5, y + 9, w - 15, 9); for (var l = 0; l < 3; l++) r(i <= paso ? '#74dba6' : '#443e80', a + 7 + l * (chica ? 4 : 8), y + 12, chica ? 2 : 5, 3);
      r('#120e30', a + 5, y + 24, w - 10, 18 - temblor);
    }
    function dibujar() {
      var i, a, b, ancho = W < 260;
      r('#28226a', 0, 0, W, 86); for (a = 0; a < W; a += 32) r('#2d2674', a, 0, 16, 86);
      r('#14103a', 0, 0, W, 4); r('#4b4585', 0, 86, W, 3);
      for (b = 89, i = 0; b < H; i++) { var alto = 5 + i * 2; r(i % 2 ? '#3a2a63' : '#352560', 0, b, W, alto); for (a = (i % 2) * 20 - 10; a < W; a += 40) r('#2c1f55', a, b, 1, alto); b += alto; }
      if (ancho) { ventana(10, 12, 60, 46); pantalla(W - 74, 10, 62, 52); }
      else {
        ventana(22, 11, Math.round(W * .2), 50);
        pantalla(Math.round(W / 2 - 80), 10, 160, 52);
        for (var k = 0; k < 3; k++) { a = W - 100 + k * 28; r('#0d0a26', a, 14, 24, 56); r('#3a3480', a + 1, 15, 22, 54);
          for (i = 0; i < 6; i++) { r('#14103a', a + 3, 18 + i * 8, 18, 6); for (var l = 0; l < 3; l++) r((Math.floor(t / 2) + i * 3 + l * 5 + k * 2) % (7 + l) < 3 ? '#74dba6' : '#2f5f6e', a + 5 + l * 5, 20 + i * 8, 2, 2); } }
      }
      for (i = 0; i < 5; i++) maquina(i);
      r('#0d0a26', 0, BANDA, W, 11); r('#6a62ae', 0, BANDA, W, 2);
      for (a = -8 + Math.floor(caja) % 8; a < W; a += 8) r('#4b4585', a, BANDA + 4, 3, 4);
      var hechos = 0; for (i = 0; i < 5; i++) if (caja > centro(i) + 1 || (i === paso && Math.abs(caja - centro(i)) < 3)) hechos++;
      r('#0d0a26', caja - 8, BANDA - 15, 16, 15); r(CAJA[hechos], caja - 7, BANDA - 14, 14, 14); r('#0d0a26', caja - 1, BANDA - 14, 2, 6);
      for (a = -12; a < 13; a++) if ((a + 40) % 2) r('#1d1450', x + a, PISO - 1, 1, 2);
      if (yo.complete && yo.naturalWidth) {
        var andando = Math.abs(x - centro(paso)) > 1.5, fila = andando ? (dir > 0 ? 0 : 1) : (paso === 4 ? 2 : 3);
        var cuadro = andando ? Math.floor(t) % 9 : (paso === 4 ? Math.floor(t) % 7 : 0);
        ctx.drawImage(yo, cuadro * 64, fila * 64, 64, 64, Math.round(x) - 32, PISO - 62, 64, 64);
      }
    }
    function tic(ahora) {
      if (!visible || ahora > hasta) { corriendo = false; dibujar(); return; }
      if (ahora - ultimo > 60) {
        ultimo = ahora; t++;
        var meta = centro(paso), d = meta - x, v = Math.max(6, Math.abs(d) / 12);
        dir = d < 0 ? -1 : 1; x = Math.abs(d) <= v ? meta : x + dir * v;
        var dc = meta - caja, vc = Math.max(6, Math.abs(dc) / 12); caja = Math.abs(dc) <= vc ? meta : caja + (dc < 0 ? -vc : vc);
        dibujar();
      }
      requestAnimationFrame(tic);
    }
    function andar() { hasta = performance.now() + 4800; if (!corriendo && visible) { corriendo = true; requestAnimationFrame(tic); } }
    function ir(n) {
      paso = n;
      lis.forEach(function (li, i) { li.classList.toggle('activa', i === n); $('button', li).setAttribute('aria-pressed', i === n); });
      if (quieto.matches) { x = caja = centro(n); dibujar(); } else andar();
    }
    medir(); if (quieto.matches) x = caja = centro(0);
    lis.forEach(function (li, i) { $('button', li).addEventListener('click', function () { ir(i); }); });
    cv.addEventListener('click', function (e) { ir(Math.min(4, Math.floor(e.offsetX / cv.clientWidth * 5))); });
    addEventListener('resize', function () { medir(); if (quieto.matches || !corriendo) x = caja = Math.max(x < 0 ? x : 0, centro(paso)); dibujar(); });
    ir(0); yo.addEventListener('load', dibujar); iconos.forEach(function (m) { m.addEventListener('load', dibujar); }); dibujar();
    if ('IntersectionObserver' in window) new IntersectionObserver(function (e) { visible = e[0].isIntersecting; if (visible && !quieto.matches) andar(); }, { threshold: .35 }).observe(cv); else visible = true;
  })();

  pedir();
})();
