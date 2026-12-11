/* The Soultied app, rebuilt as a clickable prototype: Home, Letters, Watch, Play and Us.
   Words come from window.APP (prototype/soultied_app.yaml). Nothing here is sent anywhere. */
(function () {
  'use strict';
  var A = window.APP;
  if (!A) { return; }
  function $(id) { return document.getElementById(id); }
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }

  // ---------- pixel icons: one letter per pixel ----------
  var INK = { k: '#2B1E1C', t: '#B8674F', b: '#E2B359', s: '#8A9A72', p: '#FFF8EA', c: '#7A5A48', n: '#1B1F3A', w: '#FFFFFF' };
  var ICONS = {
    home: ['...kkkk...', '..kttttk..', '.kttttttk.', 'kttttttttk', '.kppppppk.', '.kppkkppk.', '.kppkcppk.', '.kkkkkkkk.'],
    letter: ['kkkkkkkkkk', 'kpkppppkpk', 'kppkppkppk', 'kpppkkpppk', 'kppppppppk', 'kpppptpppk', 'kkkkkkkkkk'],
    tv: ['.k....k...', '..k..k....', 'kkkkkkkkkk', 'knnnnnnnbk', 'knsnnnnnnk', 'knnnnnnnbk', 'kkkkkkkkkk', '.k......k.'],
    play: ['kk......', 'kkkk....', 'kkkkkk..', 'kkkkkkkk', 'kkkkkk..', 'kkkk....', 'kk......'],
    hearts: ['.kk...kk.', 'kttk.kttk', 'ktttkttbk', 'kttttttbk', '.kttttttk', '..kttttk.', '...kttk..', '....kk...'],
    heart: ['.tt.tt.', 'ttttbtt', 'ttttttt', '.ttttt.', '..ttt..', '...t...'],
    trophy: ['bbbbbbbb', 'b.bbbb.b', '.bbbbbb.', '..bbbb..', '...bb...', '..cccc..', '.cccccc.'],
    firefly: ['...bb...', '...bb...', 'bbbppbbb', 'bbbppbbb', '...bb...', '...bb...'],
    flame: ['...t....', '..tt....', '.ttbt...', '.tbbtt..', 'ttbpbtt.', 'tbbpbbt.', '.tbbbt..', '..ttt...'],
    star: ['...bb...', '...bb...', 'bbbbbbbb', '.bbbbbb.', '..bbbb..', '.bb..bb.', 'bb....bb'],
    pencil: ['......tt', '.....tbt', '....bbt.', '...bbb..', '..bbb...', '.pbb....', 'kpp.....', 'kk......'],
    coin: ['..bbbb..', '.bppbbb.', 'bpbbbbcb', 'bbbbbbcb', 'bbbbbbcb', '.bbbbcb.', '..bccb..'],
    pan: ['.kkkkk....', 'kcccccckkk', 'kcccccck..', '.kkkkkk...'],
    boat: ['....p....', '...pp....', '..ppp....', '....k....', 'ttttttttt', '.ttttttt.', '..nnnnn..'],
    rope: ['tt......', '.tt.....', '..tbt...', '...tbt..', '....tt..', '.....tt.', '......tt'],
    note: ['bbbbbbb', 'bkkkkkb', 'bbbbbbb', 'bkkkkbb', 'bbbbbbb', 'bkkkbbb', 'bbbbbbb'],
    photo: ['kkkkkkkk', 'kppppppk', 'kpnnbbpk', 'kpssnnpk', 'kpsssspk', 'kppppppk', 'kkkkkkkk'],
    mic: ['..tt..', '.tttt.', '.tttt.', '.tttt.', 'k.tt.k', '.k..k.', '..kk..', '..kk..'],
    mug: ['.p.p....', 'p.p.....', 'kkkkkk..', 'kppppkkk', 'kppppk.k', 'kppppkkk', '.kkkk...'],
    film: ['kkkkkkkk', 'kpkpkpkp', 'kkkkkkkk', 'ktttbbbk', 'kkkkkkkk', 'kpkpkpkp', 'kkkkkkkk'],
    pen: ['....kbb', '...kbbk', '..kbbk.', '.kbbk..', 'kpbk...', 'kpk....', 'kk.....'],
    flower: ['...bb...', '..bttb..', '.bt..tb.', '..bttb..', '...bb...', '.s.ss.s.', 'k.kkkk.k', 'kkkkkkkk'],
    lantern: ['...kk...', '..kbbk..', '.kbppbk.', '.kbppbk.', '.kbbbbk.', '..kbbk..', '...kk...'],
    dice: ['kkkkkkk', 'kpppppk', 'kpkpkpk', 'kpppppk', 'kpkpkpk', 'kpppppk', 'kkkkkkk'],
    knight: ['..kkk..', '.kpppk.', 'kppkppk', '.kkppk.', '..kppk.', '.kppppk', 'kkkkkkk'],
    carrom: ['kkkkkkkk', 'ktpppptk', 'kppbbppk', 'kpbttbpk', 'kpbttbpk', 'kppbbppk', 'ktpppptk', 'kkkkkkkk'],
    door: ['.cccccc.', '.ckkkkc.', '.ckkkkc.', '.ckkkbc.', '.ckkkkc.', '.ckkkkc.', 'cccccccc']
  };
  function pix(name, label) {
    var rows = ICONS[name] || ICONS.heart, w = rows[0].length, h = rows.length, rects = '';
    rows.forEach(function (row, y) { for (var x = 0; x < w; x++) { var c = INK[row[x]]; if (c) { rects += '<rect x="' + x + '" y="' + y + '" width="1" height="1" fill="' + c + '"/>'; } } });
    return '<svg class="pix" viewBox="0 0 ' + w + ' ' + h + '" width="' + w + '" height="' + h + '"' + (label ? ' role="img" aria-label="' + esc(label) + '"' : ' aria-hidden="true"') + '>' + rects + '</svg>';
  }

  var STATUS_ICONS =
    '<svg width="18" height="11" viewBox="0 0 18 11" aria-hidden="true"><rect x="0" y="7" width="3" height="4" rx="1"/><rect x="5" y="5" width="3" height="6" rx="1"/>' +
    '<rect x="10" y="2.5" width="3" height="8.5" rx="1"/><rect x="15" y="0" width="3" height="11" rx="1"/></svg>' +
    '<svg width="16" height="11" viewBox="0 0 16 11" aria-hidden="true"><path d="M8 2.2c2.3 0 4.4.9 6 2.4l1.2-1.2A10 10 0 0 0 8 .5 10 10 0 0 0 .8 3.4L2 4.6a8.4 8.4 0 0 1 6-2.4z"/>' +
    '<path d="M8 5.6c1.4 0 2.6.5 3.6 1.4l1.2-1.2A6.6 6.6 0 0 0 8 3.9a6.6 6.6 0 0 0-4.8 1.9L4.4 7A5 5 0 0 1 8 5.6z"/><path d="M8 9.2 10.2 7a3.2 3.2 0 0 0-4.4 0z"/></svg>' +
    '<svg width="26" height="12" viewBox="0 0 26 12" aria-hidden="true"><rect x=".5" y=".5" width="22" height="11" rx="3" fill="none" stroke="currentColor" opacity=".5"/>' +
    '<rect x="2" y="2" width="16" height="8" rx="1.5" fill="#6fd36b"/><rect x="23.5" y="4" width="2" height="4" rx="1" opacity=".5"/></svg>';

  // ---------- state ----------
  var TABS = ['home', 'letters', 'watch', 'play', 'us'];
  var NAV_ICON = { home: 'home', letters: 'letter', watch: 'tv', play: 'play', us: 'hearts' };
  var st = {
    tab: TABS.indexOf(location.hash.slice(1)) >= 0 ? location.hash.slice(1) : 'home',
    together: !/state=alone/.test(location.search),
    nudge: true, chip: 0, card: 0, picks: [], wallTab: 0, colour: 'butter', wall: A.us.wall.slice(), counting: 0, playing: false
  };

  function toast(words) {
    var t = $('toast'); t.textContent = words; t.classList.add('on');
    clearTimeout(toast.t); toast.t = setTimeout(function () { t.classList.remove('on'); }, 2200);
  }

  // ---------- screens ----------
  function home() {
    var h = A.home, room = st.together ? 'generated/app_room_together.png' : 'generated/app_room_alone.png';
    var top = '<div class="s-hometop"><div><h1 class="s-h1">' + esc(h.title) + '</h1><p class="s-sub">' + esc(st.together ? h.days : h.day_one) + '</p></div>' +
      '<span class="s-coins">' + pix('pen') + ' ' + pix('coin') + ' ' + esc(h.coins) + '</span></div>';
    var pic = '<div class="s-room"><img alt="Your pixel room, with ' + (st.together ? 'both of you on the couch' : 'Rohan\'s seat saved') + '" src="' + room + '">' +
      (st.together ? '' : '<span class="s-seat"><span class="s-chip">' + esc(h.partner) + '</span></span>') + '<div class="s-hearts" id="hearts"></div></div>';
    if (!st.together) {
      return top + pic + '<div class="s-card s-invite"><h3>' + esc(h.seat_title) + '</h3><p>' + esc(h.seat_note) + '</p>' +
        '<a class="s-btn" href="index.html#4" style="display:block;text-align:center;text-decoration:none">' + esc(h.invite) + ' →</a></div>';
    }
    var moods = '<div class="s-moods"><div class="s-mood"><b>' + esc(h.me) + '</b><span>' + esc(h.me_mood) + '</span></div>' +
      '<div class="s-mood them"><b>' + esc(h.partner) + '</b><span>' + esc(h.partner_mood) + '</span></div></div>';
    var nudge = st.nudge ? '<div class="s-card s-nudge">' + pix('heart') + '<p>' + esc(h.nudge) + '</p>' +
      '<button type="button" class="s-btn sage" data-do="hug">' + esc(h.hug) + '</button><button type="button" class="ok" data-do="ok">' + esc(h.ok) + '</button></div>' : '';
    return top + pic + moods + nudge;
  }

  function letters() {
    var L = A.letters, total = L.pairs.length;
    var chips = '<div class="s-chips">' + L.chips.map(function (c, i) {
      return '<button type="button" class="s-chip' + (i === st.chip ? ' on' : '') + '" data-chip="' + i + '">' + esc(c) + (i === 1 ? ' <span style="color:var(--terracotta)">■</span>' : '') + '</button>';
    }).join('') + '</div>';
    var prog = '';
    for (var i = 0; i < total; i++) { prog += '<i class="' + (i < st.card ? 'on' : i === st.card ? 'first' : '') + '"></i>'; }
    var body;
    if (st.card >= total) {
      body = '<h3>' + esc(L.question) + '</h3><p class="done">' + esc(L.done) + '</p><button type="button" class="s-btn light" data-do="again">↺</button>';
    } else {
      var p = L.pairs[st.card];
      body = '<h3>' + esc(L.question) + '</h3><div class="s-pair"><button type="button" data-pick="0">' + esc(p[0]) + '</button><em>or</em>' +
        '<button type="button" data-pick="1">' + esc(p[1]) + '</button></div>';
    }
    var tot = '<div class="s-card s-tot"><div class="top"><span class="tag">' + esc(L.eyebrow) + '</span>' +
      esc(L.card.replace('{n}', Math.min(st.card + 1, total)).replace('{total}', total)) + '<span class="prog">' + prog + '</span></div>' + body +
      '<p class="foot">' + esc(L.footer) + '</p></div>';
    var thirty = '<div class="s-card s-line">' + pix('letter') + '<p>' + esc(L.thirty) + '</p><button type="button" class="s-btn sage" data-do="open">' + esc(L.open) + '</button></div>';
    var week = L.week.map(function (d, i) { return '<span><i class="' + (i < 3 ? 'on' : i === 3 ? 'today' : '') + '"></i>' + esc(d) + '</span>'; }).join('');
    var streak = '<div class="s-card s-streak"><h3>' + pix('flame') + esc(L.streak) + '</h3><p>' + esc(L.best) + '</p><div class="s-week">' + week + '</div></div>';
    return '<div class="s-head"><h1 class="s-h1">' + esc(L.title) + '</h1><p class="s-sub">' + esc(L.date) + '</p></div>' + chips + tot + thirty + streak;
  }

  function watch() {
    var W = A.watch;
    var count = st.counting ? '<span class="count">' + st.counting + '</span>' : '';
    return '<div class="s-head"><h1 class="s-h1">' + esc(W.title) + '</h1><p class="s-sub">' + esc(W.lead) + '</p></div>' +
      '<div class="s-screen"><img alt="" src="generated/room_together.png"><div class="over"><span class="s-eyebrow">' + esc(W.tonight) + '</span><b>' + esc(W.pick) + '</b></div>' + count + '</div>' +
      '<div class="s-live"><i></i>' + esc(st.playing ? W.playing : W.status) + '</div>' +
      '<button type="button" class="s-btn" data-do="watch" style="font-size:3.8cqw;padding:2.4cqw">▶ ' + esc(W.play) + '</button>' +
      '<div class="s-ways">' + W.ways.map(function (w) { return '<button type="button" ' + (watchItem(w) ? 'data-game="' + esc(w) + '"' : 'data-soon="1"') + '>' + esc(w) + '</button>'; }).join('') + '</div>' +
      '<p class="s-label">' + esc(W.list_title) + '</p><div class="s-list">' + W.list.map(function (w) { return '<button type="button" data-game="' + esc(w) + '">' + pix('film') + esc(w) + '<span class="go">›</span></button>'; }).join('') + '</div>';
  }

  // live tiles first (0-5), then anytime (6-14), in the app's own colours
  var TILE = ['#9c4d3e', '#4d3f7a', '#7a6a2c', '#5a3f7a', '#5b4636', '#6b3f30', '#2b3a6b', '#2d5470', '#7a3a2c',
              '#4d6a3a', '#24524e', '#5a3560', '#3a2c26', '#8a4a2c', '#211915'];
  function games(list, offset) {
    return '<div class="s-games">' + list.map(function (g, i) {
      var move = g[0] === A.play.move_title;
      return '<button type="button" class="s-game' + (move ? ' moved' : '') + '" style="background:' + TILE[(i + offset) % TILE.length] + '" data-game="' + esc(g[0]) + '" data-plus="' + (g[2] ? 1 : 0) + '">' +
        (g[2] ? '<span class="flag">' + esc(A.play.plus) + '</span>' : '') + (move ? '<span class="flag move">' + esc(A.play.your_move) + '</span>' : '') +
        pix(g[1]) + '<span>' + esc(g[0]) + '</span></button>';
    }).join('') + '</div>';
  }
  function play() {
    var P = A.play;
    return '<div class="s-head"><h1 class="s-h1">' + esc(P.title) + '</h1><p class="s-sub">' + esc(P.lead) + '</p></div>' +
      '<div class="s-asked" data-game="' + esc(P.asked) + '" data-plus="0">' + pix('trophy') + '<div><span class="s-eyebrow">' + esc(P.asked_eyebrow) + '</span><p>' + esc(P.asked) + '</p></div><span class="go">→</span></div>' +
      '<div class="s-move"><span class="s-eyebrow">' + esc(P.move_eyebrow) + '</span><h3>' + esc(P.move_title) + '</h3><p>' + esc(P.move_note) + '</p>' +
      '<button type="button" class="s-btn" data-game="' + esc(P.move_title) + '" data-plus="0">' + esc(P.move_button) + ' →</button><span class="glow">' + pix('firefly') + '</span></div>' +
      '<p class="s-label">' + esc(P.anytime) + '<span>' + esc(P.anytime_note) + '</span></p>' + games(P.games_anytime, 6) +
      '<p class="s-label">' + esc(P.live) + '<span>' + esc(P.live_note) + '</span></p>' + games(P.games_live, 0);
  }

  var SWATCH = { butter: '#f4dd8c', pink: '#f2c4c4', sage: '#cfe0b8', sky: '#c9dcef', lilac: '#dcd0ee' };
  function sticky(n, fresh) {
    var inner = n.kind === 'doodle' ? '<div class="doodle">' + pix('mug') + pix('heart') + '</div>' : esc(n.text);
    return '<div class="s-sticky ' + esc(n.colour) + (fresh ? ' new' : '') + '">' + inner + '<span class="by"><span>' + esc(n.by) + '</span><span>♡</span></span></div>';
  }
  function us() {
    var U = A.us;
    var tabs = '<div class="s-tabs">' + U.tabs.map(function (t, i) {
      return '<button type="button" class="' + (i === st.wallTab ? 'on' : '') + '" data-wall="' + i + '">' + pix(t[1]) + esc(t[0]) + '</button>';
    }).join('') + '</div>';
    var body;
    if (st.wallTab === 0) {
      body = '<div class="s-card s-compose"><label for="note">' + esc(U.note_for) + '</label><textarea id="note" maxlength="90" placeholder="' + esc(U.placeholder) + '"></textarea>' +
        '<div class="s-row"><div class="s-swatches">' + Object.keys(SWATCH).map(function (k) {
          return '<button type="button" aria-label="' + k + '" class="' + (k === st.colour ? 'on' : '') + '" data-colour="' + k + '" style="background:' + SWATCH[k] + '"></button>';
        }).join('') + '</div><button type="button" class="s-btn light" data-do="pin">' + esc(U.pin) + '</button></div></div>' +
        '<div class="s-wall" id="wall">' + st.wall.map(function (n, i) { return sticky(n, i === 0 && st.fresh); }).join('') + '</div>';
    } else if (st.wallTab === 2) {
      body = '<div class="s-card s-photos"><div class="strip"><img alt="" src="generated/studio/sample-beach.jpg"><img alt="" src="generated/kit/feel-love.png"><img alt="" src="generated/kit/feelmove-miss.gif"></div>' +
        '<h3>' + esc(U.photos_title) + '</h3><p>' + esc(U.photos_note) + '</p><a class="s-btn" href="studio.html" target="_blank" rel="noopener">' + esc(U.photos_button) + ' →</a></div>';
    } else {
      body = '<div class="s-card s-photos"><p>' + esc(U.soon) + '</p></div>';
    }
    return '<div class="s-head"><h1 class="s-h1">' + esc(U.title) + '</h1><p class="s-sub">' + esc(U.lead) + '</p></div>' + tabs + body;
  }

  var SCREENS = { home: home, letters: letters, watch: watch, play: play, us: us };

  function render() {
    var nav = TABS.map(function (k) {
      return '<button type="button" class="' + (k === st.tab ? 'on' : '') + '" data-tab="' + k + '">' + pix(NAV_ICON[k]) + esc(A.nav[k]) +
        (k === 'letters' ? '<i class="dot"></i>' : '') + '</button>';
    }).join('');
    var keep = document.querySelector('.sview') ? document.querySelector('.sview').scrollTop : 0;
    $('phone').innerHTML = '<div class="iphone"><div class="iphone-screen sapp-screen dark"><div class="status clear" style="position:relative;color:#fff">' +
      '<span class="clock">9:41</span><span class="island"><i></i></span><span class="icons" style="color:#fff">' + STATUS_ICONS + '</span></div>' +
      '<div class="sapp"><div class="sview' + (st.tab === 'home' ? ' flush' : '') + '">' + SCREENS[st.tab]() + '</div><nav class="snav">' + nav + '</nav></div>' +
      '<div class="home-bar"></div></div></div>';
    if (render.sameTab === st.tab) { document.querySelector('.sview').scrollTop = keep; }
    render.sameTab = st.tab;
    $('ad-note').textContent = A.page.notes[st.tab];
    document.querySelectorAll('[data-state]').forEach(function (b) { b.classList.toggle('on', (b.getAttribute('data-state') === 'together') === st.together); });
  }

  function hearts() {
    var box = $('hearts'); if (!box) { return; }
    for (var i = 0; i < 6; i++) {
      var s = document.createElement('span');
      s.style.left = (38 + Math.random() * 24) + '%'; s.style.animationDelay = (i * 0.18) + 's';
      s.innerHTML = pix('heart'); box.appendChild(s);
    }
  }

  // Every game opens, Plus or not: a sheet with the game, Play now, and an invite for the other person.
  function watchItem(name) { return ((window.ACT && ACT.watch) || []).filter(function (x) { return x.label === name; })[0]; }
  function closeGame() { document.querySelectorAll('.s-gscrim, .s-gsheet').forEach(function (n) { n.remove(); }); }
  function gameSheet(name) {
    closeGame();
    var g = ((window.ACT && ACT.games) || []).filter(function (x) { return x.label === name; })[0] || watchItem(name), watching = g && g.kind === 'watch';
    if (!g) { toast(A.play.opening.replace('{game}', name.length > 30 ? A.play.asked_eyebrow : name)); return; }
    var host = document.querySelector('#phone .sapp') || $('phone');
    host.insertAdjacentHTML('beforeend', '<button type="button" class="s-gscrim" data-do="gclose" aria-label="Close"></button>' +
      '<div class="s-gsheet" role="dialog"><span class="grab"></span><div class="gs-art" style="background:' + esc(g.tint) + '"><img alt="" src="' + esc(g.hook_png) + '"></div>' +
      '<span class="s-eyebrow">' + esc(watching ? A.watch.title : A.play[g.mode]) + (g.plus ? ' · ' + esc(A.play.plus) : '') + '</span><h3>' + esc(g.label) + '</h3><p>' + esc(g.note) + '</p>' +
      '<div class="gs-row"><button type="button" class="s-btn light" data-do="gplay" data-name="' + esc(g.label) + '">' + esc(watching ? A.watch.play : A.play.play_now) + '</button>' +
      '<a class="s-btn" href="activation.html#' + esc(g.key) + '">' + esc(A.play.invite) + ' →</a></div><p class="gs-note">' + esc(A.play.invite_note) + '</p></div>');
  }
  window.SoultiedApp = { pix: pix, status: STATUS_ICONS, esc: esc };
  if (!$('phone')) { return; }
  document.addEventListener('click', function (e) {
    var t = e.target.closest('button, [data-game]'); if (!t) { return; }
    if (t.hasAttribute('data-state')) { st.together = t.getAttribute('data-state') === 'together'; st.tab = 'home'; st.nudge = true; render(); return; }
    if (t.hasAttribute('data-tab')) { st.tab = t.getAttribute('data-tab'); history.replaceState(null, '', location.pathname + location.search + '#' + st.tab); render(); return; }
    if (t.hasAttribute('data-chip')) { st.chip = +t.getAttribute('data-chip'); render(); return; }
    if (t.hasAttribute('data-pick')) {
      t.classList.add('picked'); st.picks.push(+t.getAttribute('data-pick'));
      setTimeout(function () { st.card += 1; render(); }, 280);
      return;
    }
    if (t.hasAttribute('data-wall')) { st.wallTab = +t.getAttribute('data-wall'); render(); return; }
    if (t.hasAttribute('data-colour')) { st.colour = t.getAttribute('data-colour'); document.querySelectorAll('[data-colour]').forEach(function (b) { b.classList.toggle('on', b === t); }); return; }
    if (t.hasAttribute('data-game')) { gameSheet(t.getAttribute('data-game')); return; }
    if (t.getAttribute('data-do') === 'gclose') { closeGame(); return; }
    if (t.getAttribute('data-do') === 'gplay') { toast(A.play.opening.replace('{game}', t.getAttribute('data-name'))); closeGame(); return; }
    if (t.hasAttribute('data-soon')) { toast(A.us.soon); return; }
    var act = t.getAttribute('data-do');
    if (act === 'hug') { hearts(); toast(A.home.hugged); setTimeout(function () { st.nudge = false; render(); }, 1600); }
    if (act === 'ok') { st.nudge = false; render(); }
    if (act === 'again') { st.card = 0; st.picks = []; render(); }
    if (act === 'open') { toast(A.letters.thirty); }
    if (act === 'pin') {
      var text = ($('note').value || '').trim() || A.us.placeholder.replace('…', '.');
      st.wall.unshift({ kind: 'text', text: text, by: A.home.me, colour: st.colour }); st.fresh = true;
      render(); st.fresh = false; toast(A.us.pinned);
    }
    if (act === 'watch' && !st.counting) {
      st.playing = false; st.counting = 3; render();
      var tick = setInterval(function () {
        st.counting -= 1;
        if (!st.counting) { clearInterval(tick); st.playing = true; }
        render();
      }, 800);
    }
  });

  // page words
  $('ad-title').textContent = A.page.title; $('ad-lead').textContent = A.page.lead; $('ad-fict').textContent = A.page.fictional;
  $('ad-state-label').textContent = A.page.state_label; $('ad-alone').textContent = A.page.state_alone; $('ad-together').textContent = A.page.state_together;
  $('ad-walk').textContent = A.page.walkthrough; $('ad-invite').textContent = A.page.invite_flow; $('ad-studio').textContent = A.page.studio;
  render();
})();
