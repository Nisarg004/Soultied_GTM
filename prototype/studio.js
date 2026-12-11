/* Soultied Studio. Type a moment or add a photo; get a sticker, a moving sticker, a card and messages.
   Everything is drawn and encoded here in the browser: no photo or prompt leaves the device, and no model sees it.
   Copy comes from window.STUDIO (invite_kit/copy.yaml) and colours from config/brand.yaml. */
(function () {
  'use strict';
  var S = window.STUDIO;
  if (!S) { return; }
  function $(id) { return document.getElementById(id); }

  // ---------- colour ----------
  function hex(h) { return [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)]; }
  function mix(a, b, t) { return [0, 1, 2].map(function (i) { return Math.round(a[i] + (b[i] - a[i]) * t); }); }
  function css(c) { return 'rgb(' + c[0] + ',' + c[1] + ',' + c[2] + ')'; }
  var C = {};
  Object.keys(S.palette).forEach(function (k) { C[k] = hex(S.palette[k]); });
  var WHITE = [255, 255, 255];
  // Photos and GIFs use the brand colours plus the halfway mix of every pair, so all of it stays on brand.
  var PAL = (function () {
    var base = Object.keys(C).map(function (k) { return C[k]; }), out = base.slice();
    for (var i = 0; i < base.length; i++) { for (var j = i + 1; j < base.length; j++) { out.push(mix(base[i], base[j], 0.5)); } }
    return out;
  })();
  var GIFPAL = PAL.concat([WHITE]);

  function nearestIn(pal) {
    var cache = new Map();
    return function (r, g, b) {
      var key = (r << 16) | (g << 8) | b, hit = cache.get(key);
      if (hit !== undefined) { return hit; }
      var best = 0, bd = Infinity;
      for (var i = 0; i < pal.length; i++) {
        var p = pal[i], dr = r - p[0], dg = g - p[1], db = b - p[2], d = 2 * dr * dr + 4 * dg * dg + 3 * db * db;
        if (d < bd) { bd = d; best = i; }
      }
      cache.set(key, best);
      return best;
    };
  }
  var nearPhoto = nearestIn(PAL), nearGif = nearestIn(GIFPAL);

  // ---------- pixel drawing on a 128 x 128 grid ----------
  function canvas(w, h) { var c = document.createElement('canvas'); c.width = w; c.height = h || w; return c; }
  function grid() { var g = canvas(128).getContext('2d'); g.imageSmoothingEnabled = false; return g; }
  function box(g, x, y, w, h, c) { g.fillStyle = css(c); g.fillRect(Math.round(x), Math.round(y), Math.round(w), Math.round(h)); }
  function ob(g, x, y, w, h, c) { box(g, x - 1, y - 1, w + 2, h + 2, C.ink); box(g, x, y, w, h, c); }
  function disc(g, cx, cy, r, c) {
    for (var y = -r; y <= r; y++) { var half = Math.floor(Math.sqrt(r * r - y * y)); box(g, cx - half, cy + y, 2 * half + 1, 1, c); }
  }
  function bitmap(g, rows, x0, y0, s, c, outline) {
    rows.forEach(function (row, y) {
      for (var x = 0; x < row.length; x++) { if (row[x] === '1' && outline !== false) { box(g, x0 + x * s - 1, y0 + y * s - 1, s + 2, s + 2, C.ink); } }
    });
    rows.forEach(function (row, y) { for (var x = 0; x < row.length; x++) { if (row[x] === '1') { box(g, x0 + x * s, y0 + y * s, s, s, c); } } });
  }
  var HEART = ['01100110', '11111111', '11111111', '11111111', '01111110', '00111100', '00011000'];
  var SPARK = ['010', '111', '010'];
  var TULIP = ['10101', '11111', '11111', '01110'];
  var ZED = ['11111', '00010', '00100', '01000', '11111'];
  function heart(g, cx, cy, s) {
    bitmap(g, HEART, cx - 4 * s, cy - 4 * s, s, C.terracotta);
    if (s > 1) { box(g, cx - 3 * s + 1, cy - 3 * s, s - 1, s - 1, C.paper_light); }
  }
  function rng(seed) {
    var a = seed >>> 0;
    return function () {
      a = (a + 0x6D2B79F5) >>> 0;
      var t = Math.imul(a ^ (a >>> 15), a | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function hash(text) { var h = 2166136261; for (var i = 0; i < text.length; i++) { h = Math.imul(h ^ text.charCodeAt(i), 16777619); } return h >>> 0; }

  // ---------- the two of them ----------
  var LOOKS = [
    { skin: [198, 138, 98], hair: [58, 40, 34], top: C.sage, bottom: C.cocoa, long: true },
    { skin: [141, 90, 59], hair: [30, 21, 18], top: C.terracotta, bottom: C.starlight, long: false },
    { skin: [222, 170, 130], hair: C.cocoa, top: C.butter, bottom: mix(C.starlight, C.sage, 0.4), long: true },
    { skin: [168, 110, 74], hair: C.ink, top: mix(C.starlight, C.sage, 0.5), bottom: C.cocoa, long: false }
  ];
  var PAIRS = [[0, 1], [2, 3], [0, 3], [2, 1]];

  function person(g, x, foot, L, f) {
    ob(g, x + 2, foot - 12, 4, 12, L.bottom); ob(g, x + 7, foot - 12, 4, 12, L.bottom);
    box(g, x + 1, foot - 2, 5, 2, C.ink); box(g, x + 7, foot - 2, 5, 2, C.ink);
    ob(g, x - 2, foot - 24, 3, 10, L.top); ob(g, x + 12, foot - 24, 3, 10, L.top);
    box(g, x - 2, foot - 15, 3, 2, L.skin); box(g, x + 12, foot - 15, 3, 2, L.skin);
    ob(g, x, foot - 25, 13, 14, L.top);
    if (L.long) { ob(g, x, foot - 37, 13, 17, L.hair); }
    ob(g, x + 1, foot - 36, 11, 11, L.skin);
    ob(g, x, foot - 39, 13, 4, L.hair);
    box(g, x, foot - 36, 2, 5, L.hair); box(g, x + 11, foot - 36, 2, 5, L.hair);
    var blink = f % 8 === 6;
    box(g, x + 4, foot - 31 + (blink ? 1 : 0), 1, blink ? 1 : 2, C.ink);
    box(g, x + 8, foot - 31 + (blink ? 1 : 0), 1, blink ? 1 : 2, C.ink);
    box(g, x + 5, foot - 27, 3, 1, C.ink);
    box(g, x + 2, foot - 28, 2, 1, mix(L.skin, C.terracotta, 0.6)); box(g, x + 9, foot - 28, 2, 1, mix(L.skin, C.terracotta, 0.6));
  }
  function ghost(g, x, foot, f) {             // the seat they saved: a dashed outline where the other one should be
    var c = C.paper_light, on = f % 2;
    for (var y = foot - 39; y < foot; y += 3) { if ((y + on) % 6 < 3) { box(g, x, y, 1, 2, c); box(g, x + 12, y, 1, 2, c); } }
    for (var x2 = x; x2 < x + 13; x2 += 3) { box(g, x2, foot - 39, 2, 1, c); box(g, x2, foot - 1, 2, 1, c); }
  }
  var CLOSE = { hug: 1, love: 1, kiss: 1, anniversary: 1 };
  function couple(g, sp, f) {
    var foot = sp.foot, hop = (sp.mood === 'excited' || sp.mood === 'proud') && f ? [0, 2, 4, 2][f % 4] : 0;
    var a = LOOKS[sp.pair[0]], b = LOOKS[sp.pair[1]];
    if (sp.mood === 'miss') {
      person(g, 46, foot, a, f);
      ghost(g, 68, foot, f);
      return;
    }
    var gap = CLOSE[sp.mood] ? 13 : 19;
    person(g, 64 - gap / 2 - 13 + 3, foot - hop, a, f);
    person(g, 64 + gap / 2 - 3, foot - (hop ? 4 - hop : 0), b, f);
    if (CLOSE[sp.mood]) { ob(g, 60, foot - 20, 9, 3, a.top); }          // an arm around each other
  }

  // ---------- skies and places ----------
  var SKIES = {
    day: [mix(C.paper_light, C.starlight, 0.22), mix(C.paper_light, C.sage, 0.14)],
    morning: [mix(C.paper_light, C.butter, 0.35), mix(C.paper_light, C.terracotta, 0.28)],
    sunset: [mix(C.starlight, C.terracotta, 0.55), C.butter],
    night: [C.starlight, mix(C.starlight, C.cocoa, 0.45)],
    rain: [mix(C.paper, C.starlight, 0.5), mix(C.paper, C.starlight, 0.28)]
  };
  function skyAt(time, y, horizon) { var c = SKIES[time], band = Math.min(7, Math.floor(y / Math.ceil(horizon / 8))); return mix(c[0], c[1], band / 7); }
  function sky(g, time, horizon) {
    var h = Math.ceil(horizon / 8);
    for (var i = 0; i < 8; i++) { box(g, 0, i * h, 128, h, mix(SKIES[time][0], SKIES[time][1], i / 7)); }
  }
  function lights(g, sp, f, horizon) {
    var t = sp.time;
    if (t === 'night') {
      for (var i = 0; i < 16; i++) {
        var x = Math.floor(sp.r[i] * 124), y = Math.floor(sp.r[i + 16] * (horizon - 16));
        if (!f || (f + i) % 3) { box(g, x, y, sp.r[i + 32] > 0.7 ? 2 : 1, sp.r[i + 32] > 0.7 ? 2 : 1, C.paper_light); }
      }
      disc(g, 102, 20, 10, C.butter);
      disc(g, 107, 16, 9, skyAt(t, 16, horizon));
    } else if (t === 'sunset') {
      disc(g, 64, horizon, 15, mix(C.butter, C.paper_light, 0.35));
      disc(g, 64, horizon, 12, mix(C.butter, C.paper_light, 0.6));
    } else if (t !== 'rain') {
      var spin = f % 2;
      [[0, -14], [0, 14], [-14, 0], [14, 0], [-10, -10], [10, 10], [-10, 10], [10, -10]].forEach(function (d, i) {
        if (i < 4 || spin) { box(g, 102 + d[0] - 1, 22 + d[1] - 1, 3, 3, C.butter); }
      });
      disc(g, 102, 22, 9, C.ink); disc(g, 102, 22, 8, C.butter); box(g, 98, 18, 3, 3, C.paper_light);
    }
  }
  function cloud(g, x, y, c) { ob(g, x, y + 4, 26, 7, c); ob(g, x + 5, y, 12, 6, c); box(g, x + 1, y + 4, 24, 3, c); box(g, x + 6, y + 1, 10, 6, c); }
  function windowView(g, sp, f, x, y, w, h) {
    ob(g, x - 3, y - 3, w + 6, h + 6, C.cocoa);
    for (var i = 0; i < h; i++) { box(g, x, y + i, w, 1, mix(SKIES[sp.time][0], SKIES[sp.time][1], i / h)); }
    if (sp.time === 'night') {
      disc(g, x + w - 10, y + 10, 5, C.butter); disc(g, x + w - 7, y + 8, 5, SKIES.night[0]);
      [[6, 6], [14, 18], [24, 8], [8, 24]].forEach(function (s, i) { if (!f || (f + i) % 3) { box(g, x + s[0], y + s[1], 1, 1, C.paper_light); } });
    } else { disc(g, x + w - 10, y + 10, 5, C.butter); }
    box(g, x + w / 2 - 1, y, 2, h, C.cocoa); box(g, x, y + h / 2 - 1, w, 2, C.cocoa);
  }

  var PLACES = {
    beach: function (g, sp, f) {
      var H = 74;
      sky(g, sp.time, H); lights(g, sp, f, H);
      var sea = sp.time === 'night' ? mix(C.starlight, C.sage, 0.3) : sp.time === 'sunset' ? mix(C.starlight, C.terracotta, 0.4) : mix(mix(C.starlight, C.sage, 0.6), C.paper_light, 0.25);
      box(g, 0, H, 128, 20, sea); box(g, 0, H + 10, 128, 10, mix(sea, C.starlight, 0.2));
      var foam = mix(C.paper_light, sea, 0.2);
      [H + 3, H + 8, H + 14].forEach(function (y, i) { for (var x = ((f * 3 + i * 7) % 16) - 16; x < 128; x += 16) { box(g, x, y, 6, 1, foam); } });
      if (sp.time === 'sunset') { for (var y = H + 1; y < H + 19; y += 2) { var w = 20 - (y - H); box(g, 64 - w / 2 + (f % 2), y, w, 1, C.butter); } }
      var sand = mix(C.butter, C.paper_light, 0.45);
      box(g, 0, H + 20, 128, 34, sand);
      for (var x2 = 0; x2 < 128; x2 += 4) { box(g, x2, H + 19 + ((x2 / 4 + f) % 3 === 0 ? 1 : 0), 4, 2, C.paper_light); }
      for (var i = 0; i < 14; i++) { box(g, sp.r[i] * 128, H + 24 + sp.r[i + 20] * 30, 1, 1, mix(sand, C.cocoa, 0.3)); }
      for (var k = 0; k < 24; k++) { ob(g, 14 + Math.round(k * k / 90), 112 - k * 2, 4, 2, C.cocoa); }    // a palm, leaning in
      var tx = 20 + (f % 4 < 2 ? 0 : 1), ty = 62;
      [[-1, -1], [-1, 0], [1, -1], [1, 0], [0, -1]].forEach(function (d) {
        for (var n = 0; n < 6; n++) { ob(g, tx + d[0] * n * 3, ty + d[1] * n * 2 + Math.round(n * n / 5), 4, 3, mix(C.sage, C.ink, 0.15)); }
      });
      box(g, 106, 82, 1, 32, C.ink);                                       // a striped beach umbrella
      for (var u = 0; u < 9; u++) { var half = Math.round(Math.sqrt(81 - (8 - u) * (8 - u)) * 1.8); box(g, 106 - half, 76 + u, 2 * half + 1, 1, u === 8 ? C.ink : (Math.floor(u / 3) % 2 ? C.paper_light : C.terracotta)); }
      return { horizon: H };
    },
    mountain: function (g, sp, f) {
      var H = 86;
      sky(g, sp.time, H); lights(g, sp, f, H);
      var back = mix(C.sage, C.starlight, 0.45), front = mix(C.sage, C.starlight, 0.2);
      [[28, 38, 1.0], [84, 28, 1.1], [124, 46, 1.0]].forEach(function (p) {
        for (var y = p[1]; y < H; y++) { var half = (y - p[1]) * p[2]; box(g, p[0] - half, y, 2 * half + 1, 1, y - p[1] < 8 ? C.paper_light : back); }
      });
      box(g, 84, 20, 1, 9, C.ink); box(g, 85, 20, f % 2 ? 6 : 5, 4, C.terracotta);    // a flag on the top
      [[8, 62, 1.5], [64, 66, 1.6], [112, 60, 1.4]].forEach(function (p) {
        for (var y = p[1]; y < H; y++) { var half = (y - p[1]) * p[2]; box(g, p[0] - half, y, 2 * half + 1, 1, front); }
      });
      box(g, 0, H, 128, 42, mix(C.sage, C.paper_light, 0.15));
      for (var y2 = H; y2 < 128; y2 += 3) { var w = 8 + (y2 - H) * 0.9; box(g, 64 - w / 2 + (y2 - H) * 0.3, y2, w, 2, mix(C.butter, C.paper_light, 0.4)); }
      [8, 20, 108, 120].forEach(function (x, i) {
        var base = 112 - (i % 2) * 6;
        for (var k = 0; k < 14; k++) { box(g, x - Math.floor(k / 2), base - 22 + k, k + 1, 1, mix(C.sage, C.ink, 0.45)); }
        box(g, x - 1, base - 8, 2, 8, C.cocoa);
      });
      return { horizon: H };
    },
    city: function (g, sp, f) {
      var H = 100, night = sp.time === 'night' || sp.time === 'sunset';
      sky(g, sp.time, H); lights(g, sp, f, H);
      var far = night ? mix(C.starlight, C.cocoa, 0.2) : mix(C.starlight, C.paper, 0.6);
      var near = night ? mix(C.starlight, C.cocoa, 0.4) : mix(C.starlight, C.paper, 0.38);
      for (var i = 0; i < 10; i++) { var top = 40 + sp.r[i] * 30; box(g, i * 14 - 4, top, 13, H - top, far); }
      for (var j = 0; j < 9; j++) {
        var x = j * 15 - 2 + sp.r[j + 10] * 4, top2 = 50 + sp.r[j + 20] * 34, w = 11 + Math.round(sp.r[j + 30] * 4);
        ob(g, x, top2, w, H - top2, near);
        for (var wy = top2 + 3; wy < H - 3; wy += 5) {
          for (var wx = x + 2; wx < x + w - 2; wx += 4) {
            var seed = sp.r[(Math.floor(wx) * 7 + Math.floor(wy)) % 60];
            var lit = seed > 0.42 && !(f && (f + Math.floor(seed * 9)) % 7 === 0);
            box(g, wx, wy, 2, 2, lit ? C.butter : mix(near, C.ink, 0.25));
          }
        }
      }
      box(g, 0, H, 128, 28, mix(C.cocoa, C.ink, 0.35));
      for (var d = (f * 4) % 16 - 16; d < 128; d += 16) { box(g, d, 120, 8, 1, C.butter); }
      box(g, 112, 72, 2, 42, C.ink); ob(g, 108, 68, 10, 5, C.ink); box(g, 109, 73, 8, 2, C.butter);
      if (night) { for (var gl = 0; gl < 3; gl++) { box(g, 104 - gl * 3, 76 + gl * 4, 18 + gl * 6, 2, mix(C.butter, mix(C.cocoa, C.ink, 0.35), 0.55 + gl * 0.15)); } }
      return { horizon: H };
    },
    snow: function (g, sp, f) {
      var H = 88;
      sky(g, sp.time === 'sunset' ? 'morning' : sp.time, H); lights(g, sp, f, H);
      disc(g, 30, H + 30, 48, mix(C.paper_light, C.starlight, 0.08));
      disc(g, 104, H + 34, 46, mix(C.paper_light, C.starlight, 0.04));
      box(g, 0, H + 8, 128, 40, C.paper_light);
      [10, 22].forEach(function (x) {
        for (var k = 0; k < 16; k++) { box(g, x - Math.floor(k / 2), 92 + k, k + 1, 1, k % 5 === 0 ? C.paper_light : mix(C.sage, C.ink, 0.4)); }
      });
      disc(g, 106, 106, 9, C.ink); disc(g, 106, 106, 8, WHITE); disc(g, 106, 92, 6, C.ink); disc(g, 106, 92, 5, WHITE);
      box(g, 104, 90, 1, 1, C.ink); box(g, 108, 90, 1, 1, C.ink); box(g, 106, 93, 4, 1, C.terracotta);
      box(g, 101, 98, 11, 2, C.terracotta);
      return { horizon: H, after: function (g2, f2) {
        for (var i = 0; i < 34; i++) {
          var x = Math.floor(sp.r[i] * 128), y = Math.floor((sp.r[i + 34] * 128 + (f2 || 0) * (2 + (i % 3))) % 128);
          box(g2, x, y, i % 4 ? 1 : 2, i % 4 ? 1 : 2, WHITE);
        }
      } };
    },
    rain: function (g, sp, f) {
      var H = 90, t = sp.time === 'night' ? 'night' : 'rain';
      sky(g, t, H); if (t === 'night') { lights(g, sp, f, H); }
      cloud(g, 10 + (f % 4), 10, mix(C.paper, C.starlight, 0.35)); cloud(g, 80 - (f % 4), 18, mix(C.paper, C.starlight, 0.42));
      box(g, 0, H, 128, 38, mix(C.sage, C.starlight, 0.45));
      [[16, 116, 22], [96, 120, 26]].forEach(function (p) { box(g, p[0], p[1], p[2], 3, mix(SKIES.rain[1], C.paper_light, 0.2)); });
      return { horizon: H, after: function (g2, f2) {
        var top = sp.foot - 58;
        box(g2, 64, top + 10, 1, 36, C.ink);                                        // one umbrella for two
        for (var u = 0; u < 12; u++) {
          var half = Math.round(Math.sqrt(144 - (11 - u) * (11 - u)) * 2.1);
          box(g2, 64 - half - 1, top + u, 2 * half + 3, 1, C.ink);
          for (var s = -half; s <= half; s += 1) { box(g2, 64 + s, top + u, 1, 1, (Math.floor((s + 24) / 8) % 2) ? C.terracotta : C.paper_light); }
        }
        box(g2, 63, top + 46, 3, 1, C.ink);
        for (var i = 0; i < 46; i++) {
          var x = Math.floor(sp.r[i] * 128), y = Math.floor((sp.r[(i * 7 + 3) % 64] * 128 + (f2 || 0) * 8) % 128);
          if (Math.abs(x - 64) < 27 && y > top - 2) { continue; }
          box(g2, x, y, 1, 4, mix(C.paper_light, C.starlight, 0.25));
        }
      } };
    },
    cafe: function (g, sp, f) {
      box(g, 0, 0, 128, 128, mix(C.paper, C.butter, 0.25));
      box(g, 0, 70, 128, 58, mix(C.cocoa, C.paper, 0.35));
      for (var x = 0; x < 128; x += 8) { box(g, x, 70, 1, 58, mix(C.cocoa, C.ink, 0.2)); }
      windowView(g, sp, f, 36, 12, 56, 36);
      [20, 108].forEach(function (lx) { box(g, lx, 0, 1, 10, C.ink); ob(g, lx - 5, 10, 11, 5, C.sage); box(g, lx - 2, 15, 5, 2, f % 3 ? C.butter : C.paper_light); });
      return { horizon: 70, after: function (g2, f2) {
        ob(g2, 16, 98, 96, 6, C.cocoa); box(g2, 22, 104, 4, 24, C.cocoa); box(g2, 102, 104, 4, 24, C.cocoa);
        [42, 82].forEach(function (mx, i) {
          ob(g2, mx - 5, 89, 10, 9, C.sage); ob(g2, mx + 5, 91, 3, 4, C.sage); box(g2, mx - 4, 90, 8, 2, C.cocoa);
          for (var k = 0; k < 3; k++) { box(g2, mx - 2 + ((f2 + k + i) % 2), 81 - k * 3 - ((f2 || 0) % 3), 1, 2, C.paper_light); }
        });
        heart(g2, 64, 94, 1);
      } };
    },
    movie: function (g, sp, f) {
      box(g, 0, 0, 128, 128, C.starlight);
      var glow = f % 3 === 1 ? 0.12 : 0.18;
      for (var y = 52; y < 112; y++) { var w = 96 + (y - 52) * 0.5; box(g, 64 - w / 2, y, w, 1, mix(C.starlight, C.paper_light, glow * (1 - (y - 52) / 70))); }
      ob(g, 14, 8, 100, 46, mix(C.paper_light, C.butter, f % 3 === 1 ? 0.35 : 0.2));
      box(g, 18, 36, 92, 14, mix(C.sage, C.paper_light, 0.4)); disc(g, 88, 22, 7, C.butter);
      heart(g, 40 + (f % 8) * 4, 26, 1);
      box(g, 0, 112, 128, 16, mix(C.starlight, C.cocoa, 0.4));
      return { horizon: 112, after: function (g2, f2) {
        for (var row = 0; row < 14; row++) {
          var inset = Math.floor(row / 4);
          box(g2, 98 + inset, 104 + row, 20 - 2 * inset, 1, C.ink);
          for (var st = 0; st < 4; st++) { box(g2, 99 + inset + st * (18 - 2 * inset) / 4, 104 + row, (18 - 2 * inset) / 4, 1, st % 2 ? C.paper_light : C.terracotta); }
        }
        [[100, 100], [106, 98], [112, 100], [109, 102]].forEach(function (p) { ob(g2, p[0], p[1], 5, 4, C.paper_light); });
        if (f2) { var hop = [0, 4, 8, 10, 8, 4, 2, 0][f2 % 8]; ob(g2, 104, 94 - hop, 4, 4, C.paper_light); }
      } };
    },
    plane: function (g, sp, f) {
      var H = 98;
      sky(g, sp.time, H); lights(g, sp, f, H);
      if (sp.time !== 'night') { cloud(g, 6 + (f % 8), 44, C.paper_light); cloud(g, 84 - (f % 8), 56, C.paper_light); }
      var px = f ? ((f - 1) * 18) % 170 - 30 : 58, py = 26;
      for (var t = 0; t < 5; t++) { box(g, px - 10 - t * 8, py + 3, 5, 1, mix(C.paper_light, SKIES[sp.time][0], t * 0.18)); }
      ob(g, px, py, 28, 6, C.paper_light); ob(g, px + 26, py + 1, 4, 4, C.paper_light);
      ob(g, px + 1, py - 6, 5, 7, C.terracotta); ob(g, px + 11, py + 4, 10, 3, mix(C.paper_light, C.starlight, 0.2));
      for (var w = 0; w < 5; w++) { box(g, px + 9 + w * 3, py + 2, 1, 1, C.starlight); }
      box(g, 0, H, 128, 30, mix(C.paper, C.starlight, 0.35));
      for (var d = (f * 6) % 20 - 20; d < 128; d += 20) { box(g, d, 122, 10, 1, C.butter); }
      return { horizon: H, after: function (g2) {
        ob(g2, 94, 98, 14, 16, C.terracotta); box(g2, 97, 95, 8, 1, C.ink); box(g2, 97, 95, 1, 3, C.ink); box(g2, 104, 95, 1, 3, C.ink);
        box(g2, 94, 104, 14, 2, mix(C.terracotta, C.ink, 0.3)); ob(g2, 108, 100, 3, 5, C.butter);
        box(g2, 96, 114, 2, 1, C.ink); box(g2, 105, 114, 2, 1, C.ink);
      } };
    },
    park: function (g, sp, f) {
      var H = 88;
      sky(g, sp.time, H); lights(g, sp, f, H);
      box(g, 0, H, 128, 40, C.sage); box(g, 0, H, 128, 3, mix(C.sage, C.paper_light, 0.25));
      for (var i = 0; i < 18; i++) { box(g, sp.r[i] * 128, H + 4 + sp.r[i + 18] * 34, 1, 2, mix(C.sage, C.ink, 0.3)); }
      ob(g, 14, 64, 7, 50, C.cocoa);
      disc(g, 17, 50, 21, C.ink); disc(g, 17, 50, 20, mix(C.sage, C.ink, 0.25)); disc(g, 12, 44, 9, C.sage);
      [[8, 56], [24, 40], [26, 60]].forEach(function (p) { box(g, p[0], p[1], 2, 2, C.terracotta); });
      for (var by = 0; by < 3; by++) { for (var bx = 0; bx < 10; bx++) { box(g, 30 + bx * 7, 108 + by * 4, 7, 4, (bx + by) % 2 ? C.paper_light : C.terracotta); } }
      box(g, 29, 107, 72, 1, C.ink); box(g, 29, 120, 72, 1, C.ink);
      ob(g, 104, 104, 14, 10, C.cocoa); box(g, 106, 98, 1, 6, C.ink); box(g, 115, 98, 1, 6, C.ink); box(g, 106, 98, 10, 1, C.ink);
      return { horizon: H, after: function (g2, f2) {
        [[96, 60], [36, 40]].forEach(function (p, i) {
          var up = (f2 + i) % 2, x = p[0] + ((f2 || 0) * 2 % 10), y = p[1] - up * 2;
          box(g2, x, y, 2, up ? 3 : 2, C.butter); box(g2, x + 3, y, 2, up ? 3 : 2, C.butter); box(g2, x + 2, y, 1, 3, C.ink);
        });
      } };
    },
    cake: function (g, sp, f) {
      box(g, 0, 0, 128, 128, mix(C.paper, C.terracotta, 0.14));
      box(g, 0, 100, 128, 28, mix(C.cocoa, C.paper, 0.3));
      for (var x = 0; x < 128; x++) { box(g, x, 10 + Math.round(Math.sin(x / 128 * Math.PI) * 6), 1, 1, C.ink); }
      var cols = [C.terracotta, C.butter, C.sage];
      for (var i = 0; i < 9; i++) {
        var fx = 6 + i * 14, fy = 11 + Math.round(Math.sin(fx / 128 * Math.PI) * 6);
        for (var r = 0; r < 8; r++) { box(g, fx + Math.floor(r / 2), fy + r, 8 - r, 1, cols[i % 3]); }
      }
      return { horizon: 100, after: function (g2, f2) {
        ob(g2, 86, 102, 34, 4, C.cocoa);
        ob(g2, 90, 90, 26, 12, C.paper_light); box(g2, 90, 95, 26, 2, C.terracotta);
        ob(g2, 94, 82, 18, 8, C.paper_light); box(g2, 94, 85, 18, 1, C.terracotta);
        box(g2, 102, 74, 2, 8, C.sage); box(g2, 102, 70 + ((f2 || 0) % 2), 2, 3, C.butter);
        if (f2) {
          for (var k = 0; k < 18; k++) {
            var cx = Math.floor(sp.r[k] * 128), cy = Math.floor((sp.r[k + 18] * 128 + f2 * 5) % 128);
            box(g2, cx, cy, 2, 1, [C.terracotta, C.butter, C.sage, C.paper_light][k % 4]);
          }
        }
      } };
    },
    home: function (g, sp, f) {
      box(g, 0, 0, 128, 128, mix(C.paper, C.cocoa, 0.12));
      box(g, 0, 98, 128, 30, mix(C.cocoa, C.ink, 0.15));
      for (var y = 104; y < 128; y += 6) { box(g, 0, y, 128, 1, mix(C.cocoa, C.ink, 0.35)); }
      box(g, 18, 112, 92, 10, C.terracotta); box(g, 18, 115, 92, 2, C.butter);
      windowView(g, sp, f, 44, 12, 40, 30);
      for (var x = 0; x < 128; x++) { box(g, x, 4 + Math.round(Math.sin(x / 128 * Math.PI) * 4), 1, 1, C.ink); }
      for (var b = 0; b < 10; b++) {
        var bx = 6 + b * 13, by = 5 + Math.round(Math.sin(bx / 128 * Math.PI) * 4);
        box(g, bx, by, 3, 3, !f || (b + f) % 3 ? C.butter : mix(C.butter, C.cocoa, 0.5));
      }
      ob(g, 24, 72, 80, 28, mix(C.terracotta, C.ink, 0.25));
      ob(g, 27, 75, 36, 18, C.terracotta); ob(g, 65, 75, 36, 18, C.terracotta);
      ob(g, 18, 86, 9, 22, C.terracotta); ob(g, 101, 86, 9, 22, C.terracotta);
      box(g, 116, 58, 2, 50, C.ink); ob(g, 110, 50, 14, 9, C.butter);
      return { horizon: 98 };
    },
    // game night: a board on the wall, fairy lights, and a little table with two controllers
    game: function (g, sp, f) {
      box(g, 0, 0, 128, 128, mix(C.sage, C.ink, 0.35));
      box(g, 0, 98, 128, 30, mix(C.cocoa, C.ink, 0.2));
      for (var y = 104; y < 128; y += 6) { box(g, 0, y, 128, 1, mix(C.cocoa, C.ink, 0.4)); }
      ob(g, 38, 10, 52, 40, C.paper_light);
      for (var i = 1; i < 3; i++) { box(g, 38 + i * 17, 13, 1, 34, C.ink); box(g, 41, 10 + i * 13, 46, 1, C.ink); }
      heart(g, 46, 16, 1); heart(g, 64, 29, 1);
      if (f % 4 !== 1) { heart(g, 81, 42, 1); }
      disc(g, 81, 16, 3, C.starlight); disc(g, 47, 43, 3, C.starlight);
      for (var b = 0; b < 10; b++) { box(g, 6 + b * 13, 4 + (b % 2), 3, 3, !f || (b + f) % 3 ? C.butter : C.terracotta); }
      return { horizon: 98, after: function (g2, f2) {
        ob(g2, 40, 100, 48, 5, C.cocoa); box(g2, 46, 105, 3, 18, C.cocoa); box(g2, 79, 105, 3, 18, C.cocoa);
        [52, 72].forEach(function (cx, k) {
          ob(g2, cx - 6, 95, 12, 5, k ? C.terracotta : C.starlight);
          box(g2, cx - 4, 96, 2, 1, C.paper_light); box(g2, cx + 2, 96 + ((f2 || 0) % 2), 2, 1, C.butter);
        });
      } };
    }
  };

  // ---------- feelings drawn on top ----------
  function overlay(g, sp, f, ax, ay) {
    var m = sp.mood;
    if (m === 'love' || m === 'hug' || m === 'kiss' || m === 'anniversary') {
      for (var i = 0; i < 3; i++) {
        var rise = f ? (f * 3 + i * 9) % 27 : i * 9;
        heart(g, ax - 12 + i * 12, ay - rise, i === 1 ? 2 : 1);
      }
      if (m === 'kiss' && f % 4 > 1) { heart(g, ax, ay - 30, 3); }
    } else if (m === 'miss') {
      var drift = f ? (f % 8) * 2 : 0;
      heart(g, ax + 4 + drift, ay - 4 - drift / 2, 2);
      cloud(g, ax - 34, ay - 30, C.paper_light);
      for (var d = 0; d < 4; d++) { box(g, ax - 30 + d * 6, ay - 18 + ((f + d * 2) % 6), 1, 3, mix(C.paper_light, C.starlight, 0.3)); }
    } else if (m === 'sorry' || m === 'thanks') {
      for (var s = 0; s < (m === 'thanks' ? 3 : 1); s++) {
        var fx = ax - 26 + s * 9, sway = f ? [0, 1, 0, -1][(f + s) % 4] : 0;
        box(g, fx + 7 + sway, ay + 14, 1, 16, mix(C.sage, C.ink, 0.2));
        bitmap(g, TULIP, fx + 5 + sway, ay + 6 + s % 2 * 3, 1, [C.terracotta, C.butter, C.paper_light][s % 3]);
      }
      if (m === 'thanks') { sparkles(g, f, ax, ay); }
    } else if (m === 'proud' || m === 'excited') {
      sparkles(g, f, ax, ay);
      if (f) { for (var k = 0; k < 16; k++) { box(g, sp.r[k] * 128, (sp.r[k + 16] * 128 + f * 5) % 128, 2, 1, [C.terracotta, C.butter, C.sage, C.paper_light][k % 4]); } }
    } else if (m === 'days') {
      var up = f ? [0, 1, 2, 1][f % 4] : 0;
      ob(g, ax + 14, ay - 22 - up, 18, 18, C.paper_light); box(g, ax + 14, ay - 22 - up, 18, 5, C.terracotta);
      for (var c = 0; c < 6; c++) { var cx = ax + 16 + (c % 3) * 5, cy = ay - 15 - up + Math.floor(c / 3) * 5; box(g, cx, cy, 3, 1, C.ink); if (c < (f % 6) + 1 || !f && c < 4) { box(g, cx + 1, cy - 1, 1, 3, C.ink); } }
    } else if (m === 'night') {
      var r2 = f ? (f % 8) * 2 : 0;
      bitmap(g, ZED, ax + 12, ay - 12 - r2, 2, C.paper_light);
      bitmap(g, ZED, ax + 26, ay - 24 - r2 / 2, 1, C.paper_light);
    } else if (m === 'morning') {
      sparkles(g, f, ax, ay - 6);
    }
  }
  function sparkles(g, f, ax, ay) {
    [[-34, -12], [30, -20], [36, 8], [-28, 10]].forEach(function (p, i) { if (!f || (f + i) % 3) { bitmap(g, SPARK, ax + p[0], ay + p[1], 2, C.paper_light); } });
  }

  // One frame of the moment as a 128 x 128 picture. f = 0 is the still; 1..8 are the moving frames.
  function frame(sp, f) {
    var g = grid();
    if (sp.photo) {
      g.drawImage(sp.photo, 0, 0);
      if (sp.place === 'snow' || sp.place === 'rain') {
        for (var i = 0; i < 30; i++) {
          var x = Math.floor(sp.r[i] * 128), y = Math.floor((sp.r[i + 30] * 128 + f * (sp.place === 'rain' ? 8 : 3)) % 128);
          box(g, x, y, 1, sp.place === 'rain' ? 4 : 1, WHITE);
        }
      }
      overlay(g, sp, f, 96, 36);
      return g.canvas;
    }
    var place = PLACES[sp.place](g, sp, f);
    couple(g, sp, f);
    if (place.after) { place.after(g, f); }
    overlay(g, sp, f, 64, sp.foot - 46);
    return g.canvas;
  }

  // ---------- reading the prompt ----------
  function find(text, words) {
    var best = -1;
    words.forEach(function (w) {
      var re = new RegExp('(^|[^a-z])' + w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '(s|es)?(?![a-z])');
      var m = re.exec(text);
      if (m && (best < 0 || m.index < best)) { best = m.index; }
    });
    return best;
  }
  function earliest(text, table) {
    var key = null, at = Infinity;
    Object.keys(table).forEach(function (k) { var i = find(text, table[k].words || table[k]); if (i >= 0 && i < at) { at = i; key = k; } });
    return key;
  }
  function named(raw) {                       // "in Goa", "at Marine Drive": a place name the user wrote with a capital
    var m = /\b(?:in|at|to|from)\s+([A-Z][\w'-]+(?:\s+[A-Z][\w'-]+)?)/.exec(raw);
    return m ? m[1] : null;
  }
  function read(raw, look) {
    var text = ' ' + raw.toLowerCase().replace(/[’]/g, "'") + ' ';
    var place = earliest(text, S.places) || S.default_place, mood = earliest(text, S.moods) || S.default_mood;
    var time = earliest(text, S.times);
    if (!time) { time = ['day', 'sunset', 'night'][look % 3]; if (place === 'city' && look % 3 === 0) { time = 'night'; } }
    var name = named(raw), m = S.moods[mood], p = S.places[place];
    var where = name || p.phrase;
    function fill(t) { var s = t.replace('{place}', where); return s.charAt(0).toUpperCase() + s.slice(1); }
    var r = rng(hash(raw) + look * 7919), nums = [];
    for (var i = 0; i < 64; i++) { nums.push(r()); }
    return {
      place: place, mood: mood, time: time, pair: PAIRS[look % PAIRS.length], foot: 114, r: nums,
      caption: (S.captionOverride || ($('caption') ? $('caption').value : '') || '').trim() || m.caption,
      tag: name ? name + ' · ' + m.label : (place === S.default_place ? m.label : p.label),
      messages: [['Sweet', fill(m.sweet)], ['Flirty', fill(m.flirty)], ['Short', fill(m.short)]]
    };
  }

  // ---------- photos become pixel art ----------
  function pixelate(img, n, soft) {
    var c = canvas(n), x = c.getContext('2d'), w = img.naturalWidth, h = img.naturalHeight, s = Math.min(w, h);
    x.imageSmoothingQuality = 'high';
    x.drawImage(img, (w - s) / 2, (h - s) / 2, s, s, 0, 0, n, n);
    var id = x.getImageData(0, 0, n, n), d = id.data, buf = new Float32Array(n * n * 3);
    for (var i = 0; i < n * n; i++) {
      var r = d[i * 4], g = d[i * 4 + 1], b = d[i * 4 + 2], l = (r + g + b) / 3;
      buf[i * 3] = l + (r - l) * 1.15; buf[i * 3 + 1] = l + (g - l) * 1.15; buf[i * 3 + 2] = l + (b - l) * 1.15;   // a little more colour
    }
    function push(px, py, er, eg, eb, k) {
      if (px < 0 || px >= n || py >= n) { return; }
      var o = (py * n + px) * 3; buf[o] += er * k; buf[o + 1] += eg * k; buf[o + 2] += eb * k;
    }
    for (var y = 0; y < n; y++) {
      for (var x2 = 0; x2 < n; x2++) {
        var o = (y * n + x2) * 3, cr = Math.max(0, Math.min(255, Math.round(buf[o]))), cg = Math.max(0, Math.min(255, Math.round(buf[o + 1]))),
          cb = Math.max(0, Math.min(255, Math.round(buf[o + 2]))), p = PAL[nearPhoto(cr, cg, cb)], q = (y * n + x2) * 4;
        d[q] = p[0]; d[q + 1] = p[1]; d[q + 2] = p[2]; d[q + 3] = 255;
        if (soft) {
          var er = (cr - p[0]) * 0.8, eg = (cg - p[1]) * 0.8, eb = (cb - p[2]) * 0.8;
          push(x2 + 1, y, er, eg, eb, 7 / 16); push(x2 - 1, y + 1, er, eg, eb, 3 / 16); push(x2, y + 1, er, eg, eb, 5 / 16); push(x2 + 1, y + 1, er, eg, eb, 1 / 16);
        }
      }
    }
    x.putImageData(id, 0, 0);
    var out = grid(); out.drawImage(c, 0, 0, 128, 128);
    return out.canvas;
  }

  // Two photos, one of each of them, side by side as one pixel picture with a heart between.
  function pairPhotos(a, b, n, soft) {
    var left = pixelate(a, n, soft), right = pixelate(b, n, soft), g = grid();
    g.drawImage(left, 32, 0, 64, 128, 0, 0, 64, 128);
    g.drawImage(right, 32, 0, 64, 128, 64, 0, 64, 128);
    box(g, 63, 0, 2, 128, C.paper_light);
    heart(g, 64, 22, 2);
    return g.canvas;
  }

  // ---------- sticker, card ----------
  function rrect(x, l, t, w, h, r) { x.beginPath(); x.roundRect(l, t, w, h, r); }
  function fitFont(x, text, weight, size, max) {
    do { x.font = weight + ' ' + size + 'px "Pixelify Sans"'; size -= 1; } while (x.measureText(text).width > max && size > 8);
    return x.measureText(text).width;
  }
  function stickerCanvas(scene, caption, k, W) {
    var c = canvas(W), x = c.getContext('2d'), win = 128 * k, x0 = Math.round((W - win) / 2), y0 = 15 * k;
    rrect(x, x0 - 4 * k, y0 - 4 * k, win + 8 * k, win + 8 * k, 15 * k); x.fillStyle = '#fff'; x.fill();
    rrect(x, x0 - k, y0 - k, win + 2 * k, win + 2 * k, 12 * k); x.fillStyle = css(C.ink); x.fill();
    x.save(); rrect(x, x0, y0, win, win, 11 * k); x.clip(); x.imageSmoothingEnabled = false; x.drawImage(scene, x0, y0, win, win); x.restore();
    if (caption) {
      var tw = fitFont(x, caption, '700', 13 * k, W - 26 * k), ph = 18 * k, pw = tw + 12 * k, px = (W - pw) / 2, py = y0 + win - 3 * k;
      rrect(x, px - 3 * k, py - 3 * k, pw + 6 * k, ph + 6 * k, (ph + 6 * k) / 2); x.fillStyle = '#fff'; x.fill();
      rrect(x, px - k, py - k, pw + 2 * k, ph + 2 * k, (ph + 2 * k) / 2); x.fillStyle = css(C.ink); x.fill();
      rrect(x, px, py, pw, ph, ph / 2); x.fillStyle = css(C.paper_light); x.fill();
      x.fillStyle = css(C.ink); x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText(caption, W / 2, py + ph / 2 + k * 0.5);
    }
    return c;
  }
  function wrap(x, text, width) {
    var lines = [], line = '';
    text.split(' ').forEach(function (word) {
      var t = line ? line + ' ' + word : word;
      if (x.measureText(t).width <= width || !line) { line = t; } else { lines.push(line); line = word; }
    });
    return line ? lines.concat([line]) : lines;
  }
  function cardCanvas(scene, tag, line) {
    var W = 1080, H = 540, c = canvas(W, H), x = c.getContext('2d');
    x.fillStyle = css(C.paper); x.fillRect(0, 0, W, H);
    x.fillStyle = css(C.ink); x.fillRect(42, 42, 1011, 471);
    x.fillRect(28, 28, 1011, 471); x.fillStyle = css(C.paper_light); x.fillRect(33, 33, 1001, 461);
    x.fillStyle = css(C.ink); x.fillRect(63, 66, 394, 394);
    x.imageSmoothingEnabled = false; x.drawImage(scene, 68, 71, 384, 384);
    var left = 506, width = 480, label = tag.toUpperCase();
    var tw = fitFont(x, label, '700', 30, width - 48);
    x.fillStyle = css(C.ink); x.fillRect(left, 96, tw + 48, 58);
    x.fillStyle = css(C.terracotta); x.fillRect(left + 4, 100, tw + 40, 50);
    x.fillStyle = css(C.paper_light); x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText(label, left + 24 + tw / 2, 126);
    var size = 42, lines;
    do { x.font = '500 ' + size + 'px "Pixelify Sans"'; lines = wrap(x, '“' + line + '”', width); size -= 2; } while (lines.length > 5 && size > 20);
    x.fillStyle = css(C.ink); x.textAlign = 'left'; x.textBaseline = 'top';
    lines.forEach(function (l, i) { x.fillText(l, left, 190 + i * (size + 18)); });
    x.font = '500 20px "Pixelify Sans"'; x.fillStyle = css(C.cocoa); x.fillText('soultied.app', left, 448);
    return c;
  }

  // ---------- GIF, written by hand: 8 frames, brand palette, see-through background ----------
  function lzw(px, min) {
    var out = [], cur = 0, nbits = 0, clear = 1 << min, eoi = clear + 1, next = eoi + 1, size = min + 1, table = new Map();
    function emit(code) { cur |= code << nbits; nbits += size; while (nbits >= 8) { out.push(cur & 255); cur >>>= 8; nbits -= 8; } }
    emit(clear);
    var prefix = px[0];
    for (var i = 1; i < px.length; i++) {
      var k = px[i], key = (prefix << 8) | k, got = table.get(key);
      if (got !== undefined) { prefix = got; continue; }
      emit(prefix);
      if (next === 4096) { emit(clear); next = eoi + 1; size = min + 1; table = new Map(); }
      else { if (next >= (1 << size)) { size++; } table.set(key, next++); }
      prefix = k;
    }
    emit(prefix); emit(eoi);
    if (nbits > 0) { out.push(cur & 255); }
    return out;
  }
  function gif(frames, w, h, pal, delay) {
    var clearIndex = pal.length, bits = 1;
    while ((1 << bits) < pal.length + 1) { bits++; }
    var out = [];
    function b(v) { out.push(v & 255); }
    function w16(v) { b(v); b(v >> 8); }
    function str(s) { for (var i = 0; i < s.length; i++) { b(s.charCodeAt(i)); } }
    str('GIF89a'); w16(w); w16(h); b(0x80 | ((bits - 1) << 4) | (bits - 1)); b(0); b(0);
    for (var i = 0; i < (1 << bits); i++) { var c = pal[i] || [0, 0, 0]; b(c[0]); b(c[1]); b(c[2]); }
    b(0x21); b(0xFF); b(11); str('NETSCAPE2.0'); b(3); b(1); w16(0); b(0);           // loop forever
    frames.forEach(function (px) {
      b(0x21); b(0xF9); b(4); b((2 << 2) | 1); w16(delay); b(clearIndex); b(0);
      b(0x2C); w16(0); w16(0); w16(w); w16(h); b(0);
      var min = Math.max(2, bits), data = lzw(px, min);
      b(min);
      for (var k = 0; k < data.length; k += 255) { var n = Math.min(255, data.length - k); b(n); for (var j = 0; j < n; j++) { out.push(data[k + j]); } }
      b(0);
    });
    b(0x3B);
    return new Uint8Array(out);
  }
  function indices(c) {
    var d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data, n = d.length / 4, px = new Uint8Array(n);
    for (var i = 0; i < n; i++) { var o = i * 4; px[i] = d[o + 3] < 128 ? GIFPAL.length : nearGif(d[o], d[o + 1], d[o + 2]); }
    return px;
  }

  // ---------- the page ----------
  var state = { mode: 'prompt', look: 0, photo: null, photoKey: '', pixel: null, out: null };
  var GIF_SCALE = 2, GIF_SIZE = 340, FRAMES = 8, FRAME_CS = 14;

  function text(id, value) { var el = $(id); if (el) { el.textContent = value; } }
  function toast(words) { var t = $('toast'); t.textContent = words; t.classList.add('on'); clearTimeout(toast.t); toast.t = setTimeout(function () { t.classList.remove('on'); }, 2200); }

  function fill() {
    text('title', S.title); text('lead', S.lead); text('privacy', S.privacy); text('back', '← ' + S.back);
    text('tab-prompt', S.tab_prompt); text('tab-photo', S.tab_photo);
    text('prompt-label', S.prompt_label); $('prompt').placeholder = S.prompt_hint;
    text('photo-label', S.photo_label); text('photo-note', S.photo_note); text('photo-button', S.photo_button);
    text('samples-label', S.sample_photos); text('say-label', S.say_label); $('say').placeholder = S.say_hint;
    text('px-label', S.detail_label); text('soft-label', S.soft_label); text('caption-label', S.caption_label);
    text('make', S.make); text('shuffle', S.shuffle);
    text('h-sticker', S.out_sticker); text('h-gif', S.out_gif); text('h-card', S.out_card); text('h-msg', S.out_messages);
    ['s-sticker', 's-gif', 's-card'].forEach(function (id) { text(id, S.save); });
    document.querySelectorAll('[data-add]').forEach(function (b) { b.textContent = S.add; });
    $('chips').innerHTML = S.chips.map(function (c) { return '<button type="button">' + c.replace(/</g, '&lt;') + '</button>'; }).join('');
    $('samples').innerHTML = S.samples.map(function (src, i) { return '<button type="button" data-sample="' + i + '"><img alt="Sample photo ' + (i + 1) + '" src="' + src + '"></button>'; }).join('');
    $('prompt').value = S.chips[0];
    $('px-value').textContent = $('px').value;
  }

  function spec() {
    if (state.mode === 'photo' && state.photo) {
      var n = +$('px').value, soft = $('soft').checked, key = state.photoKey + n + soft;
      if (state.pixelKey !== key) { state.pixel = pixelate(state.photo, n, soft); state.pixelKey = key; }
      var sp = read($('say').value || S.say_hint, state.look);
      sp.photo = state.pixel;
      return sp;
    }
    return read($('prompt').value || S.prompt_hint, state.look);
  }

  function make() {
    document.body.classList.add('busy'); $('make').disabled = true;
    setTimeout(function () {
      var sp = spec(), still = frame(sp, 0);
      var sticker = stickerCanvas(still, sp.caption, 3, 512);
      var frames = [];
      for (var f = 1; f <= FRAMES; f++) { frames.push(indices(stickerCanvas(frame(sp, f), sp.caption, GIF_SCALE, GIF_SIZE))); }
      var bytes = gif(frames, GIF_SIZE, GIF_SIZE, GIFPAL, FRAME_CS);
      if (state.out && state.out.gifUrl) { URL.revokeObjectURL(state.out.gifUrl); }
      var gifBlob = new Blob([bytes], { type: 'image/gif' });
      var card = cardCanvas(still, sp.tag, sp.messages[0][1]);
      state.out = { sp: sp, sticker: sticker.toDataURL('image/png'), gifBlob: gifBlob, gifUrl: URL.createObjectURL(gifBlob),
                    card: card.toDataURL('image/png'), cardSmall: card.toDataURL('image/jpeg', 0.88) };
      $('o-sticker').src = state.out.sticker; $('o-sticker').alt = 'Sticker: ' + sp.caption;
      $('o-gif').src = state.out.gifUrl; $('o-gif').alt = 'Moving sticker: ' + sp.caption;
      $('o-card').src = state.out.card; $('o-card').alt = 'Card: ' + sp.messages[0][1];
      $('s-sticker').href = state.out.sticker; $('s-gif').href = state.out.gifUrl; $('s-card').href = state.out.card;
      $('o-msgs').innerHTML = sp.messages.map(function (m, i) {
        return '<li><span class="kind">' + m[0] + '</span><p>' + m[1].replace(/</g, '&lt;') + '</p>' +
          '<span class="row"><button type="button" class="btn" data-copy="' + i + '">' + S.copy + '</button></span></li>';
      }).join('');
      document.body.classList.remove('busy'); $('make').disabled = false;
    }, 20);
  }

  // Saved picks show up in the Yours tab on Aanya's invite sheet in the walkthrough.
  var KEY = 'soultied.studio.v1', KEEP = 12;
  function saved() { try { return JSON.parse(localStorage.getItem(KEY) || '[]'); } catch (e) { return []; } }
  function keep(item) {
    var list = [item].concat(saved()).slice(0, KEEP);
    while (list.length) {
      try { localStorage.setItem(KEY, JSON.stringify(list)); return true; } catch (e) { list.pop(); }
    }
    return false;
  }
  function add(kind) {
    var o = state.out; if (!o) { return; }
    var stamp = Date.now().toString(36), label = o.sp.caption;
    function done(ok) { toast(ok ? S.added : S.copied); }
    if (kind === 'sticker') { done(keep({ id: 'y-' + stamp, label: label, src: o.sticker })); }
    if (kind === 'card') { done(keep({ id: 'n-y' + stamp, label: o.sp.tag, src: o.cardSmall, text: o.sp.messages[0][1] })); }
    if (kind === 'gif') {
      var fr = new FileReader();
      fr.onload = function () { done(keep({ id: 'y-' + stamp, label: label, src: fr.result, clear: fr.result })); };
      fr.readAsDataURL(o.gifBlob);
    }
  }

  function load(src, key) {
    var img = new Image();
    img.onload = function () { state.photo = img; state.photoKey = key; make(); };
    img.src = src;
  }

  // The renderer, for other pages (the invite sheet's "make your own").
  window.SoultiedStudio = { read: read, frame: frame, gif: gif, saved: saved, sticker: stickerCanvas, indices: indices, palette: GIFPAL,
    pixelate: pixelate, pair: pairPhotos, fonts: Promise.all([document.fonts.load('700 30px "Pixelify Sans"'), document.fonts.load('500 30px "Pixelify Sans"')]) };
  if (!$('panel')) { return; }

  document.addEventListener('click', function (e) {
    var t = e.target.closest('button'); if (!t) { return; }
    if (t.hasAttribute('data-mode')) {
      state.mode = t.getAttribute('data-mode');
      document.querySelectorAll('[data-mode]').forEach(function (b) { b.classList.toggle('on', b === t); });
      $('mode-prompt').hidden = state.mode !== 'prompt'; $('mode-photo').hidden = state.mode !== 'photo';
      if (state.mode === 'photo' && !state.photo) { document.querySelector('[data-sample]').click(); } else { make(); }
      return;
    }
    if (t.parentNode.id === 'chips') { $('prompt').value = t.textContent; make(); return; }
    if (t.hasAttribute('data-sample')) {
      document.querySelectorAll('[data-sample]').forEach(function (b) { b.classList.toggle('on', b === t); });
      var i = +t.getAttribute('data-sample');
      if (!$('say').value) { $('say').value = i ? 'city lights at night, love you' : 'beach trip, miss you'; }
      load(S.samples[i], 'sample' + i);
      return;
    }
    if (t.id === 'shuffle') { state.look += 1; make(); return; }
    if (t.hasAttribute('data-add')) { add(t.getAttribute('data-add')); return; }
    if (t.hasAttribute('data-copy')) {
      var words = state.out.sp.messages[+t.getAttribute('data-copy')][1];
      (navigator.clipboard ? navigator.clipboard.writeText(words) : Promise.reject()).then(function () { toast(S.copied); }, function () { toast(words); });
    }
  });
  $('panel').addEventListener('submit', function (e) { e.preventDefault(); make(); });
  $('file').addEventListener('change', function () {
    var file = this.files && this.files[0]; if (!file) { return; }
    document.querySelectorAll('[data-sample]').forEach(function (b) { b.classList.remove('on'); });
    load(URL.createObjectURL(file), 'file' + file.name + file.size);
  });
  $('px').addEventListener('input', function () { $('px-value').textContent = this.value; });
  $('px').addEventListener('change', make);
  $('soft').addEventListener('change', make);

  fill();
  Promise.all([document.fonts.load('700 30px "Pixelify Sans"'), document.fonts.load('500 30px "Pixelify Sans"')]).then(make, make);
})();
