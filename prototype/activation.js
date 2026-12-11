/* Activation, end to end. Aanya's Soultied app on the left, Rohan's phone on the right.
   One journey: invite → he opens it → takes his seat → a first moment together → he comes back the next day.
   Words: window.APP.activation_demo (soultied_app.yaml). Moments and stickers: window.ACT. Custom stickers: window.SoultiedStudio. */
(function () {
  'use strict';
  var D = window.APP && window.APP.activation_demo, ACT = window.ACT, H = window.APP && window.APP.home, K = window.SoultiedApp;
  if (!D || !ACT || !K) { return; }
  var pix = K.pix, esc = K.esc;
  function $(id) { return document.getElementById(id); }
  // desktop.html sets body.desk: same journey, drawn as two laptop screens, with its own words where they differ.
  var DESK = document.body.classList.contains('desk');
  if (DESK && D.desktop) {
    D = Object.assign({}, D);
    D.hints = Object.assign({}, D.hints, D.desktop.hints);
    D.sheet = Object.assign({}, D.sheet, D.desktop.sheet);
  }

  var STATES = ['alone', 'sheet', 'sent', 'chat', 'landing', 'joining', 'together', 'first', 'end', 'day2', 'day2open', 'answered'];
  var STEP_OF = { alone: 0, sheet: 0, sent: 0, chat: 1, landing: 1, joining: 2, together: 2, first: 3, end: 3, day2: 4, day2open: 4, answered: 4 };
  var JUMP = ['alone', 'chat', 'together', 'first', 'day2'];
  var EXTRA_IDS = ['fm-love', 'f-miss', 'f-hug', 'fm-smooch', 'n-movie', 'n-seat'];

  var S;
  function fresh() {
    return { state: 'alone', moment: 'movie', extras: ['fm-love'], sub: '', count: 0, rohanPick: null, aanyaPick: null, jar: [null, null, null, null, 'a', null, null, null, null],
      app: 'whatsapp', turn: 'r', prompt: (window.STUDIO && STUDIO.chips[0]) || '', photos: [null, null], look: 0, custom: null, making: false, weekDone: 2, dayPick: null, faces: null, pack: [], packPick: [], packing: false, art: null, artStyle: null, walls: null, hangAnim: false, svc: 0, notMoved: false, wlink: '', wchat: [] };
  }
  S = fresh();

  function moment(key) {
    var all = ACT.moments.concat(ACT.games || [], ACT.watch || []);
    for (var i = 0; i < all.length; i++) { if (all[i].key === key) { return all[i]; } }
    return ACT.moments[0];
  }
  var G = D.games, W = D.watch;
  function isGame(key) { return /^game-|^custom-game$/.test(key || S.moment); }
  function isWatch(key) { return /^watch-|^custom-watch$/.test(key || S.moment); }
  // three kinds of invite: a moment, a game, or something to watch together
  function kindOf(key) { return isGame(key) ? 'games' : isWatch(key) ? 'watch' : 'moments'; }
  function isCustom() { return S.moment === 'custom' || S.moment === 'custom-game' || S.moment === 'custom-watch'; }
  // what a custom invite links to: the couch, a game for a custom game, the screen for a custom watch invite
  function baseMoment() { return moment(S.moment === 'custom-game' ? 'game-fireflies' : S.moment === 'custom-watch' ? 'watch-cosy' : 'seat'); }
  function extra(id) {
    var all = [].concat(allSetItems(), ACT.extras.game || [], ACT.extras.watch || [], ACT.extras.feelings || [], ACT.extras.notes || [], ACT.extras.stickers || [], ACT.extras.gifs || [], ACT.extras.cards || [], yours());
    for (var i = 0; i < all.length; i++) { if (all[i].id === id) { return all[i]; } }
    return null;
  }
  // the library's tabs; a game invite puts the game stickers first
  function libTabs() {
    var E = ACT.extras, tabs = [['feelings', E.feelings || []], ['gifs', E.gifs || []], ['stickers', E.stickers || []],
      ['notes', E.notes || []], ['cards', E.cards || []], ['yours', yours()]], game = ['game', E.game || []], watch = ['watch', E.watch || []];
    var own = curSet() ? [['set', setItems(S.moment), moment(S.moment).label]] : [];
    if (isGame()) { return own.concat([game, watch], tabs); }
    if (isWatch()) { return own.concat([watch, game], tabs); }
    return tabs.slice(0, 5).concat([game, watch], tabs.slice(5));
  }
  function libFirst() { return curSet() ? 'set' : isGame() ? 'game' : isWatch() ? 'watch' : 'feelings'; }
  var GAME_IDS = ['gs-gameon', 'gs-yourmove', 'gs-letyouwin', 'gs-rematch', 'gs-chai', 'gs-crown'];
  var WATCH_IDS = ['ws-popcorn', 'ws-holdhand', 'ws-seat', 'ws-oneep', 'ws-nospoilers', 'ws-dontlook'];
  function rowIds(n) {
    var base = curSet() ? setItems(S.moment).map(function (x) { return x.id; }) : isGame() ? GAME_IDS : isWatch() ? WATCH_IDS : EXTRA_IDS;
    return S.extras.filter(function (id) { return base.indexOf(id) < 0; }).concat(base).slice(0, n);
  }
  // The picked game's (or watch pick's) own set: five feeling stickers, two sweet cards, and what you made for it.
  var SETS = ACT.sets || {}, MINE = {};
  function curSet() { return isCustom() ? null : SETS[S.moment] || null; }
  function setItems(key) { var st = SETS[key]; return st ? (MINE[key] || []).concat(st.stickers, st.cards) : []; }
  function allSetItems() {
    var out = []; Object.keys(SETS).forEach(function (k) { out = out.concat(setItems(k)); }); return out;
  }
  // The game's own words: overview, how it works, five sweet messages. The chosen message is what gets sent.
  var SH = D.share;
  function words(key) {
    key = key || S.moment; var m = /^(game|watch)-(.+)$/.exec(key || '');
    return m && D.sets[m[1]] ? D.sets[m[1]][m[2]] || null : null;
  }
  function noteOf(m) {
    var w = m && words(m.key);
    return w && w.messages && S.msg ? w.messages[S.msg] || m.note : m.note;
  }
  function yours() { return (window.SoultiedStudio && window.SoultiedStudio.saved) ? window.SoultiedStudio.saved() : []; }
  function isCard(id) { return /^[nc]-/.test(id); }
  // The sweet library: every sticker, moving sticker, note and card in the kit, plus what you made in the Studio.
  function library() {
    var L = D.library, E = ACT.extras, tabs = libTabs();
    var tab = S.libTab || libFirst();
    return '<button type="button" class="lib-scrim' + (S.libOpen ? ' opening' : '') + '" data-go="libclose" aria-label="Close"></button><div class="lib' + (S.libOpen ? ' opening' : '') + '" role="dialog" aria-label="' + esc(L.title) + '">' +
      '<span class="lib-grab"></span><div class="lib-head"><div><span class="s-eyebrow">' + esc(L.eyebrow) + '</span><h3>' + esc(L.title) + '</h3></div>' +
      '<span class="lib-count">' + esc(L.count.replace('{n}', S.extras.length)) + '</span></div>' +
      '<div class="lib-tabs">' + tabs.map(function (t) {
        return '<button type="button" data-libtab="' + t[0] + '" class="' + (t[0] === tab ? 'on' : '') + '">' + esc(t[2] || L.tabs[t[0]]) + '<small>' + t[1].length + '</small></button>';
      }).join('') + '</div>' +
      '<div class="lib-panes">' + tabs.map(function (t) {
        return '<div class="lib-grid' + (t[0] === tab ? ' on' : '') + '" data-pane="' + t[0] + '">' + (t[1].length ? t[1].map(function (x) {
          var on = S.extras.indexOf(x.id) >= 0;
          return '<button type="button" data-extra="' + esc(x.id) + '" class="' + (on ? 'on' : '') + '"><span class="lib-art"><img decoding="async" alt="" src="' + esc(x.src) + '"></span><span class="lib-lbl">' + esc(x.label) + '</span></button>';
        }).join('') : '<a class="lib-empty" href="studio.html">' + esc(L.empty) + '</a>') + '</div>';
      }).join('') + '</div>' +
      '<button type="button" class="s-btn lib-done" data-go="libclose">' + esc(L.done) + '</button></div>';
  }
  function syncLib() {
    var box = $('pa'), tab = S.libTab || libFirst();
    box.querySelectorAll('[data-libtab]').forEach(function (b) { b.classList.toggle('on', b.getAttribute('data-libtab') === tab); });
    box.querySelectorAll('[data-pane]').forEach(function (g) { g.classList.toggle('on', g.getAttribute('data-pane') === tab); });
    box.querySelectorAll('[data-pane] [data-extra]').forEach(function (b) { b.classList.toggle('on', S.extras.indexOf(b.getAttribute('data-extra')) >= 0); });
    box.querySelectorAll('.lib-count, .st-count').forEach(function (c) { c.textContent = D.library.count.replace('{n}', S.extras.length); });
  }
  function firstKey() { return S.moment === 'custom' ? 'seat' : isGame() ? 'game' : isWatch() ? 'movie' : S.moment; }
  // A game invite starts with a game together: the first move, titled with the game Aanya picked.
  function F() {
    if (isWatch()) {
      var show = S.moment === 'custom-watch' ? W.custom_label : moment(S.moment).label;
      return Object.assign({}, D.first.movie, { title: show, invite: W.first_invite.replace('{show}', show.toLowerCase()) });
    }
    if (!isGame()) { return D.first[firstKey()]; }
    var name = S.moment === 'custom-game' ? G.custom_label : moment(S.moment).label;
    return Object.assign({}, D.first.game, { title: name, invite: G.first_invite.replace('{game}', name) });
  }
  function shortLink(url) { return url.replace('https://', '').replace(/&d=.*$/, ''); }

  // ---------- phone frames ----------
  var WA = {
    back: '<svg viewBox="0 0 24 24"><path d="M15 5l-7 7 7 7" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    video: '<svg viewBox="0 0 24 24"><rect x="2.5" y="6" width="13" height="12" rx="3" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M15.5 10.5l5-3v9l-5-3z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></svg>',
    call: '<svg viewBox="0 0 24 24"><path d="M6.6 3.5l2.6 3.2-1.6 2.4a12 12 0 0 0 7.3 7.3l2.4-1.6 3.2 2.6-1.6 3a3 3 0 0 1-3 1.1A17 17 0 0 1 2.5 8.1a3 3 0 0 1 1.1-3z" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/></svg>',
    more: '<svg viewBox="0 0 24 24"><circle cx="5" cy="12" r="1.8"/><circle cx="12" cy="12" r="1.8"/><circle cx="19" cy="12" r="1.8"/></svg>',
    plus: '<svg viewBox="0 0 24 24"><path d="M12 5v14M5 12h14" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>',
    sticker: '<svg viewBox="0 0 24 24"><path d="M5 4h14a1 1 0 0 1 1 1v8.5L13.5 20H5a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1z M13.5 20v-5.5a1 1 0 0 1 1-1H20" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/></svg>',
    camera: '<svg viewBox="0 0 24 24"><path d="M4 8h3l2-2.5h6L17 8h3a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1z" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/><circle cx="12" cy="13" r="3.5" fill="none" stroke="currentColor" stroke-width="1.7"/></svg>',
    mic: '<svg viewBox="0 0 24 24"><rect x="9" y="3" width="6" height="11" rx="3" fill="currentColor"/><path d="M6 11a6 6 0 0 0 12 0M12 17v4" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>',
    bubble: '<svg viewBox="0 0 24 24" width="60%"><path d="M12 3a9 9 0 0 0-7.8 13.5L3 21l4.6-1.2A9 9 0 1 0 12 3z" fill="#fff"/></svg>'
  };
  function phone(label, what, inner, opts) {
    opts = opts || {};
    return '<div class="ac-label"><span><b>' + esc(label) + '</b> · <i>' + esc(what) + '</i></span></div>' +
      '<div class="iphone"><div class="iphone-screen ' + (opts.app ? 'sapp-screen dark' : '') + '">' +
      '<div class="status' + (opts.app ? ' clear' : '') + '" style="position:' + (opts.app ? 'relative' : 'absolute') + ';' + (opts.app ? 'color:#fff' : '') + '">' +
      '<span class="clock">' + esc(opts.time || D.lock_time) + '</span><span class="island"><i></i></span><span class="icons"' + (opts.app ? ' style="color:#fff"' : '') + '>' + K.status + '</span></div>' +
      inner + '<div class="home-bar"></div></div></div>';
  }
  function app(inner, flush, tab) {
    return '<div class="sapp"><div class="sview' + (flush ? ' flush' : '') + '">' + inner + '</div><nav class="snav">' +
      ['home', 'letters', 'watch', 'play', 'us'].map(function (k, i) {
        var nav = k === 'home' || k === 'play' || k === 'watch' ? ' data-nav="' + k + '"' : ' tabindex="-1"';
        return '<button type="button" class="' + (k === (tab || 'home') ? 'on' : '') + '"' + nav + '>' + pix(['home', 'letter', 'tv', 'play', 'hearts'][i]) + esc(window.APP.nav[k]) + '</button>';
      }).join('') + '</nav></div>';
  }
  // Moments or games: the two kinds of invite, one switch on the invite sheet.
  function kindTabs(cls) {
    var on = kindOf();
    return '<div class="' + cls + '">' + ['moments', 'games', 'watch'].map(function (k) {
      return '<button type="button" data-kind="' + k + '" class="' + (k === on ? 'on' : '') + '">' + esc(G['tab_' + k]) + '</button>';
    }).join('') + '</div>';
  }
  function modeTag(x) { return '<i class="gmode ' + x.mode + '">' + esc(x.kind === 'watch' ? W.tonight : G[x.mode]) + '</i>' + (x.plus ? '<i class="gplus">' + esc(G.plus.split(' ')[0]) + '</i>' : ''); }
  // Aanya's Play tab: every game in Soultied, each one an invite.
  // the app's own game tiles: its colours, its icons, a Plus flag; anytime games first, as in the app
  function gameTiles(mode) {
    return '<div class="s-games">' + ACT.games.filter(function (x) { return x.mode === mode; }).map(function (x) {
      return '<button type="button" class="s-game' + (x.game === 'escape' ? ' escape' : '') + '" style="background:' + esc(x.tint) + '" data-pickmoment="' + esc(x.key) + '">' +
        (x.plus ? '<span class="flag">' + esc(window.APP.play.plus) + '</span>' : '') + pix(x.icon) + '<span>' + esc(x.label) + '</span></button>';
    }).join('') + '</div>';
  }
  // Aanya's Watch tab: what to watch together tonight, each one an invite.
  function watchTiles() {
    return '<div class="s-games">' + ACT.watch.map(function (x) {
      return '<button type="button" class="s-game" style="background:' + esc(x.tint) + '" data-pickmoment="' + esc(x.key) + '">' + pix(x.icon) + '<span>' + esc(x.label) + '</span></button>';
    }).join('') + '</div>';
  }

  // The Watch tab as the app has it: the service, "my person hasn't moved in yet", the room's TV, put something on.
  function watchTop(desk) {
    var svc = W.services[S.svc], RM = W;
    var tabs = W.services.map(function (n, i) { return '<button type="button" class="wt-svc' + (i === S.svc ? ' on' : '') + '" data-svc="' + i + '">' + esc(n) + '</button>'; }).join('');
    var moved = '<button type="button" class="wt-check' + (S.notMoved ? ' on' : '') + '" data-go="notmoved"><i></i>' + esc(W.not_moved) + '</button>';
    var invite = S.notMoved ? '<div class="wt-invite"><b>' + esc(W.invite_cta) + '</b><p>' + esc(W.invite_note) + '</p>' +
      '<button type="button" class="' + (desk ? 'st-btn' : 's-btn') + tap(true) + '" data-go="watchinvite">' + esc(SH.share_invite) + ' →</button></div>' : '';
    var put = '<div class="wt-put"><span>' + esc(RM.put_title) + '</span><input id="wt-link" autocomplete="off" placeholder="' + esc(RM.paste_ph.replace('{service}', svc)) + '" value="' + esc(S.wlink) + '">' +
      '<div class="wt-btns"><button type="button" data-go="wpaste">' + esc(RM.paste) + '</button><button type="button" class="put' + (S.wlink ? tap(!S.notMoved) : '') + '" data-go="wput"' + (S.wlink ? '' : ' disabled') + '>' + esc(RM.put) + '</button></div></div>';
    return '<div class="wt' + (desk ? ' desk' : '') + '"><p class="wt-sub">' + esc(W.service_sub.replace('{service}', svc)) + '</p><div class="wt-svcs">' + tabs + '</div>' + moved + invite +
      '<div class="wt-tv"><img alt="" src="' + roomSrc(false) + '"><span class="wt-play">▶</span></div>' + put + '</div>';
  }
  function watchPage() {
    return app('<div class="s-head"><h1 class="s-h1">' + esc(W.title) + '</h1></div>' + watchTop(false) +
      '<div class="gplay"><p class="s-label">' + esc(W.picks_title) + '<span>' + esc(W.tonight_note) + '</span></p>' + watchTiles() +
      '<button type="button" class="grow custom" data-pickmoment="custom-watch"><span class="spark">✦</span><span class="gt"><b>' + esc(W.custom_title) + '</b><span>' + esc(W.custom_hint) + '</span></span><span class="go">›</span></button></div>', false, 'watch');
  }
  function backTo() { return isWatch() ? 'watch' : 'play'; }
  function detailBits() {
    var m = moment(S.moment), w = words() || {}, st = curSet();
    var teaser = st ? st.stickers.slice(0, 3).map(function (x) { return '<img alt="" src="' + esc(x.clear || x.src) + '">'; }).join('') : '';
    return { m: m, w: w, teaser: teaser,
      steps: (w.how || []).map(function (x, i) { return '<li><b>' + (i + 1) + '</b><span>' + esc(x) + '</span></li>'; }).join(''),
      link: shortLink(m.links.messages || m.links.whatsapp) };
  }
  function detailPage() {
    var b = detailBits(), m = b.m;
    return app('<div class="gd"><button type="button" class="gd-back" data-go="back">‹ ' + esc(SH['back_' + backTo()]) + '</button>' +
      '<div class="gd-hero" style="background:' + esc(m.tint) + '"><img alt="" src="' + esc(m.hook_gif) + '">' + (m.plus ? '<span class="flag">' + esc(window.APP.play.plus) + '</span>' : '') + '</div>' +
      '<div class="gd-tags">' + modeTag(m) + '</div><h1 class="s-h1">' + esc(m.label) + '</h1><p class="gd-about">' + esc(b.w.about || m.line) + '</p>' +
      '<h4>' + esc(SH.how) + '</h4><ol class="gd-steps">' + b.steps + '</ol>' +
      '<h4>' + esc(SH.gets) + '</h4><div class="gd-gets"><span class="gd-pile">' + b.teaser + '</span><span>' + esc(SH.gets_note) + '</span></div>' +
      '<div class="gd-btns"><button type="button" class="s-btn" data-go="share">' + esc(SH.share_invite) + ' →</button>' +
      '<button type="button" class="s-btn light" data-go="sharelink">' + esc(SH.share_link) + '</button></div>' +
      '<p class="gd-copied' + (S.copied ? ' on' : '') + '">' + esc(SH.copied) + ' <u>' + esc(b.link) + '</u></p></div>', false, backTo());
  }
  // The share screen for one game: a sweet message, stickers or a card, then the app to send it with.
  function shareBody(phoneCls) {
    var w = words() || {}, st = curSet(), m = moment(S.moment), at = S.msg || 0;
    var msgs = (w.messages || [m.note]).map(function (t, i) {
      return '<button type="button" data-msg="' + i + '" class="' + (i === at ? 'on' : '') + '"><i></i><span>' + esc(t) + '</span></button>';
    }).join('');
    var tile = function (x) {
      return '<button type="button" data-extra="' + esc(x.id) + '" class="' + (S.extras.indexOf(x.id) >= 0 ? 'on' : '') + '" title="' + esc(x.label) + '"><img alt="' + esc(x.label) + '" src="' + esc(x.clear || x.src) + '"></button>';
    };
    var stickers = (MINE[S.moment] || []).concat(st.stickers).map(tile).join('');
    var cards = st.cards.map(tile).join('');
    return { msgs: '<div class="sh-msgs">' + msgs + '</div>', stickers: '<div class="sh-stk">' + stickers + '</div>', cards: '<div class="sh-cards">' + cards + '</div>' };
  }
  function playPage() {
    return app('<div class="s-head"><span class="s-eyebrow">' + esc(G.eyebrow) + '</span><h1 class="s-h1" style="margin-top:1cqw">' + esc(G.title) + '</h1><p class="s-sub" style="margin-top:1.4cqw">' + esc(G.lead) + '</p></div>' +
      '<div class="gplay"><p class="s-label">' + esc(G.anytime) + '<span>' + esc(G.anytime_note) + '</span></p>' + gameTiles('anytime') +
      '<p class="s-label">' + esc(G.live) + '<span>' + esc(G.live_note) + '</span></p>' + gameTiles('live') +
      '<button type="button" class="grow custom" data-pickmoment="custom-game"><span class="spark">✦</span><span class="gt"><b>' + esc(G.custom_title) + '</b><span>' + esc(G.custom_hint) + '</span></span><span class="go">›</span></button></div>', false, 'play');
  }
  // Plain glyphs, not the apps' own logos (brand rule: no service logos).
  // The share apps' own icons, so the invite looks like what people tap every day (ruled 11 Dec 2026: an exception to "no service logos").
  var APPIC = {
    whatsapp: '<svg viewBox="0 0 24 24"><path d="M12 3.2a8.8 8.8 0 0 0-7.6 13.2L3.2 20.8l4.5-1.2A8.8 8.8 0 1 0 12 3.2z" fill="none" stroke="#fff" stroke-width="1.7" stroke-linejoin="round"/><path d="M9.1 7.6c.3 0 .6 0 .8.5l.8 1.9c.1.3 0 .5-.1.7l-.6.7c-.1.2-.1.4 0 .6.7 1.2 1.7 2.1 2.9 2.7.2.1.4.1.6-.1l.7-.8c.2-.2.4-.3.7-.2l1.8.9c.3.1.4.3.4.6 0 .5-.2 1.1-.6 1.4-.6.5-1.4.7-2.2.5-1.6-.4-3-1.3-4.2-2.5-1.1-1.1-2-2.5-2.3-4-.2-.8 0-1.7.6-2.3.2-.4.5-.6.7-.6z" fill="#fff"/></svg>',
    snapchat: '<svg viewBox="0 0 24 24"><path d="M12 3.4c2.6 0 4.6 2 4.6 4.6v2.1c.5.3 1.2.2 1.7 0 .5-.1.8.5.4.8-.6.4-1.3.6-1.9.9.4 1.5 1.6 2.9 3.2 3.4.4.1.4.6 0 .8-.7.3-1.5.4-2.2.6l-.3 1.1c-.9-.1-1.8-.1-2.6.2-1 .4-1.8 1.4-2.9 1.4s-1.9-1-2.9-1.4c-.8-.3-1.7-.3-2.6-.2l-.3-1.1c-.7-.2-1.5-.3-2.2-.6-.4-.2-.4-.7 0-.8 1.6-.5 2.8-1.9 3.2-3.4-.6-.3-1.3-.5-1.9-.9-.4-.3-.1-.9.4-.8.5.2 1.2.3 1.7 0V8c0-2.6 2-4.6 4.6-4.6z" fill="#fff" stroke="#111" stroke-width="1.1" stroke-linejoin="round"/></svg>',
    instagram: '<svg viewBox="0 0 24 24"><rect x="4" y="4" width="16" height="16" rx="4.6" fill="none" stroke="#fff" stroke-width="1.9"/><circle cx="12" cy="12" r="3.8" fill="none" stroke="#fff" stroke-width="1.9"/><circle cx="16.6" cy="7.4" r="1.15" fill="#fff"/></svg>',
    messages: '<svg viewBox="0 0 24 24"><path d="M12 4.5c4.7 0 8.5 3.1 8.5 7s-3.8 7-8.5 7c-.9 0-1.8-.1-2.6-.3L5.3 20l1.1-3.4C4.6 15.3 3.5 13.5 3.5 11.5c0-3.9 3.8-7 8.5-7z" fill="#fff"/></svg>',
    copy: '<svg viewBox="0 0 24 24"><path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1" fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round"/></svg>'
  };
  function appIcon(app) { return APPIC[app === 'copy' ? 'messages' : app]; }
  var PUSH_APP = { whatsapp: 'WhatsApp', snapchat: 'Snapchat', instagram: 'Instagram', copy: 'Messages' };
  function tap(on) { return on ? ' tap' : ''; }

  // ---------- Aanya's side ----------
  function roomTop(together) {
    return '<div class="s-hometop"><div><h1 class="s-h1">' + esc(H.title) + '</h1><p class="s-sub">' + esc(together ? H.days.replace(/^\d+/, '1').replace('days', 'day') : H.day_one) + '</p></div>' +
      '<span class="s-coins">' + pix('pen') + ' ' + pix('coin') + ' ' + esc(H.coins) + '</span></div>' +
      '<div class="s-room" style="height:86cqw"><img alt="" src="' + roomSrc(together) + '">' +
      (together ? '' : '<span class="s-seat"><span class="s-chip">' + esc(H.partner) + '</span></span>') + '<div class="burst" id="burst-a"></div></div>';
  }
  function track(level) {
    var st = D.status, rows = [[st.sent, 1], [st.delivered, 2], [level >= 4 ? st.opened : st.looking, level >= 3 ? (level >= 4 ? 4 : 3) : 9], [st.joined, 5]];
    return '<div class="s-card track"><ol>' + rows.map(function (r, i) {
      var cls = i === 2 && level === 3 ? 'live' : (level >= r[1] && r[1] !== 9 ? 'ok' : '');
      if (i === 2 && level === 3) { cls = 'live'; }
      return '<li class="' + cls + '"><i>' + (cls === 'ok' ? '✓' : '') + '</i>' + esc(r[0]) + '</li>';
    }).join('') + '</ol></div>';
  }
  function aanyaHome() {
    var s = S.state;
    if (s === 'alone' && S.page === 'play') { return playPage(); }
    if (s === 'alone' && S.page === 'watch') { return watchPage(); }
    if (s === 'alone' && S.page === 'detail') { return detailPage(); }
    if (s === 'alone') {
      return app(roomTop(false) + '<div class="s-card s-invite"><h3>' + esc(H.seat_title) + '</h3><p>' + esc(H.seat_note) + '</p>' +
        '<button type="button" class="s-btn' + tap(true) + '" data-go="sheet" style="width:100%">' + esc(H.invite) + ' →</button></div>', true);
    }
    if (s === 'sent' || s === 'chat') { return app(roomTop(false) + track(2), true); }
    if (s === 'landing' || s === 'joining') { return app(roomTop(false) + track(3), true); }
    if (s === 'together') {
      return app(roomTop(true) + '<div class="banner">' + pix('hearts') + esc(D.partner_joined) + '</div>' +
        '<div class="s-card first"><h3>' + esc(F().title) + '</h3><p class="wait">' + esc(F().waiting) + '</p></div>', true);
    }
    return app(roomTop(true) + week(), true);
  }
  function week() {
    var w = D.day2;
    return '<div class="s-card track week"><h3 style="margin:0 0 2cqw;font:600 3.8cqw var(--pixel)">' + esc(w.week_title) + '</h3><ol>' + w.week.map(function (item, i) {
      var cls = i < S.weekDone ? 'ok' : (i === S.weekDone && S.state === 'day2open' ? 'live' : '');
      return '<li class="' + cls + '"><i>' + (cls === 'ok' ? '✓' : '') + '</i>' + esc(cls === 'live' ? w.answering : item) + '</li>';
    }).join('') + '</ol></div>';
  }
  function sheet() {
    var sh = D.sheet, m = isCustom() ? null : moment(S.moment);
    var mom;
    if (isWatch()) {
      mom = '<div class="mom games" style="grid-template-columns:repeat(3,1fr)">' + ACT.watch.map(function (x) {
        return '<button type="button" data-moment="' + esc(x.key) + '" class="' + (x.key === S.moment ? 'on' : '') + '"><img alt="" src="' + esc(x.hook_png) + '">' + esc(x.label) + '</button>';
      }).join('') + '<button type="button" data-moment="custom-watch" class="custom wide' + (S.moment === 'custom-watch' ? ' on' : '') + '"><span class="spark">✦</span>' + esc(W.custom_tile) + '</button></div>';
    } else if (isGame()) {
      mom = '<div class="mom games" style="grid-template-columns:repeat(3,1fr)">' + ACT.games.map(function (x) {
        return '<button type="button" data-moment="' + esc(x.key) + '" class="' + (x.key === S.moment ? 'on' : '') + '"><img alt="" src="' + esc(x.hook_png) + '">' + esc(x.label) + (x.plus ? '<i class="gplus">+</i>' : '') + '</button>';
      }).join('') + '<button type="button" data-moment="custom-game" class="custom wide' + (S.moment === 'custom-game' ? ' on' : '') + '"><span class="spark">✦</span>' + esc(G.custom_tile) + '</button></div>';
    } else {
      mom = '<div class="mom" style="grid-template-columns:repeat(3,1fr)">' + ACT.moments.map(function (x) {
        return '<button type="button" data-moment="' + esc(x.key) + '" class="' + (x.key === S.moment ? 'on' : '') + '"><img alt="" src="' + esc(x.hook_png) + '">' + esc(x.label.split(' ').slice(-2).join(' ')) + '</button>';
      }).join('') + '<button type="button" data-moment="custom" class="custom' + (S.moment === 'custom' ? ' on' : '') + '"><span class="spark">✦</span>' + esc(sh.custom_tile) + '</button></div>';
    }
    mom = kindTabs('kinds') + mom;
    var body, focused = S.share && curSet();
    if (focused) {
      var sb = shareBody();
      mom = '<button type="button" class="gd-back" data-go="detail">‹ ' + esc(moment(S.moment).label) + '</button>';
      body = '<h4>' + esc(SH.pick_msg) + '</h4>' + sb.msgs +
        '<h4>' + esc(SH.stickers) + '<span>' + esc(SH.stickers_note) + '</span></h4>' + sb.stickers + ownMaker() +
        '<h4>' + esc(SH.cards) + '<span>' + esc(SH.cards_note) + '</span></h4>' + sb.cards +
        '<h4>' + esc(sh.preview) + '</h4><div class="prev"><img alt="" src="' + esc(m.hook_gif) + '"><p><span class="pnote">' + esc(noteOf(m)) + '</span> <u>' + esc(shortLink(m.links.whatsapp)) + '</u></p></div>';
    } else if (isCustom()) {
      body = maker();
    } else {
      var row = rowIds(5);
      var total = (curSet() ? setItems(S.moment).length : 0) + ['game', 'watch', 'feelings', 'gifs', 'stickers', 'notes', 'cards'].reduce(function (n, k) { return n + (ACT.extras[k] || []).length; }, 0) + yours().length;
      var xs = row.map(extra).filter(Boolean).map(function (x) {
        return '<button type="button" data-extra="' + esc(x.id) + '" class="' + (S.extras.indexOf(x.id) >= 0 ? 'on' : '') + '" title="' + esc(x.label) + '"><img alt="' + esc(x.label) + '" src="' + esc(x.src) + '"></button>';
      }).join('') + '<button type="button" class="more" data-go="lib"><b>+' + (total - 5) + '</b>' + esc(D.library.more) + '</button>';
      body = '<h4>' + esc(isGame() ? G.extras : isWatch() ? W.extras : sh.extras) + '<span>' + esc(isGame() ? G.extras_note : isWatch() ? W.extras_note : sh.extras_note) + '</span></h4><div class="xtr">' + xs + '</div>' + ownMaker() +
        '<h4>' + esc(sh.preview) + '</h4><div class="prev"><img alt="" src="' + esc(m.hook_gif) + '"><p>' + esc(noteOf(m)) + ' <u>' + esc(shortLink(m.links.whatsapp)) + '</u></p></div>';
    }
    var ready = !isCustom() || S.custom;
    var drawer = S.lib ? library() : '';
    return app('<div class="s-head"><span class="s-eyebrow">' + esc(sh.eyebrow) + '</span><h1 class="s-h1" style="margin-top:1cqw">' + esc(focused ? SH.title.replace('{name}', moment(S.moment).label) : isGame() ? G.title : isWatch() ? W.title : sh.moment) + '</h1></div>' +
      '<div class="sheet2' + (focused ? ' focused' : '') + '">' + mom + body +
      '<h4>' + esc(sh.via) + '</h4><div class="via">' + Object.keys(ACT.apps).map(function (k) {
        return '<button type="button" data-app="' + k + '" class="' + k + (k === S.app ? ' on' : '') + '" aria-label="' + esc(ACT.apps[k]) + '" title="' + esc(ACT.apps[k]) + '"><i class="appic">' + APPIC[k] + '</i></button>';
      }).join('') + '</div>' +
      '<p class="vnote how">' + esc(ACT.how[S.app] || '') + '</p>' +
      '<button type="button" class="s-btn sendbtn' + tap(ready) + '" data-go="send"' + (ready ? '' : ' disabled style="opacity:.5"') + '>' + esc(sh.send) + ' →</button></div>') + drawer;
  }
  function makerWords() {
    var K2 = S.moment === 'custom-game' ? G : S.moment === 'custom-watch' ? W : null;
    return { title: K2 ? K2.custom_title : D.sheet.custom_title, note: K2 ? K2.custom_note : D.sheet.custom_note,
             chips: K2 ? K2.chips : (window.STUDIO ? STUDIO.chips.slice(0, 4) : []) };
  }
  function maker() {
    var sh = D.sheet, c = S.custom, mw = makerWords();
    var chips = mw.chips.map(function (t) { return '<button type="button" class="s-chip" data-chip="' + esc(t) + '">' + esc(t.split(',')[0]) + '</button>'; }).join('');
    function slot(i, name) {
      var p = S.photos[i];
      return '<label class="slot' + (p ? ' has' : '') + '">' + (p ? '<img alt="" src="' + esc(p.src) + '">' : '<span>＋</span>') + '<em>' + esc(name) + '</em>' +
        '<input type="file" accept="image/*" data-photo="' + i + '" hidden></label>';
    }
    var out = c && !c.fromFaces ? '<div class="made"><div class="made-stage"><img alt="Your moving sticker" src="' + c.gif + '"></div>' +
      '<div class="made-side"><img class="made-card" alt="Your card" src="' + c.card + '"><p class="made-msg">“' + esc(c.message) + '”</p>' +
      '<button type="button" class="s-btn light" data-go="remake">' + esc(sh.remake) + '</button></div></div>' : '';
    return '<div class="maker"><h4 style="margin:0">' + esc(mw.title) + '</h4><p class="vnote" style="margin:0">' + esc(mw.note) + '</p>' +
      '<label class="mlabel" for="mk-prompt">' + esc(sh.prompt_label) + '</label><input id="mk-prompt" class="mk-input" type="text" value="' + esc(S.prompt) + '">' +
      '<div class="s-chips" style="margin:0">' + chips + '</div>' +
      couplePhoto(false) +
      '<button type="button" class="s-btn' + tap(!c && !S.faces) + '" data-go="make" style="width:100%">' + esc(S.making ? sh.making : sh.make) + ' ✦</button>' + out +
      faceBlock(false) + '<p class="vnote" style="margin:0">🔒 ' + esc(sh.privacy) + '</p></div>';
  }

  // ---------- Rohan's side ----------
  function lock(morning, push) {
    return '<div class="lock' + (morning ? ' morning' : '') + '"><div class="ld">' + esc(morning ? D.lock_date2 : D.lock_date) + '</div>' +
      '<div class="lt">' + esc(morning ? D.lock_time2 : D.lock_time) + '</div><div class="notes">' + (push || '') + '</div>' +
      '<div class="bottom"><i></i><i></i></div></div>';
  }
  // The notification comes from the app Aanya picked, worded the way that app words it.
  function pushWho() { return S.app === 'instagram' ? 'aanya sent you a message' : S.app === 'snapchat' ? 'Aanya sent you a Chat' : 'Aanya'; }
  function pushText() { return isCustom() ? D.sheet.custom_message : noteOf(moment(S.moment)); }
  function waPush() {
    var text = pushText(), who = pushWho();
    return '<button type="button" class="push tap" data-go="chat"><span class="ic ' + S.app + '">' + appIcon(S.app) + '</span><span><b>' + esc(PUSH_APP[S.app]) + ' · ' + esc(who) + '</b><span>' + esc(text) + '</span></span><small>' + esc(D.now) + '</small></button>';
  }
  // Snapchat: his chats list with a new Snap from Aanya, then the Snap itself.
  var IC = {
    search: '<svg viewBox="0 0 24 24"><circle cx="10.5" cy="10.5" r="6.5" fill="none" stroke="currentColor" stroke-width="2.2"/><path d="M15.5 15.5l5 5" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg>',
    addf: '<svg viewBox="0 0 24 24"><circle cx="10" cy="8" r="4" fill="none" stroke="currentColor" stroke-width="2"/><path d="M3 20c.8-4 3.6-6 7-6s6.2 2 7 6M19 6v6M16 9h6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>',
    cam: '<svg viewBox="0 0 24 24"><path d="M4 8h3l2-2.5h6L17 8h3a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1z" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round"/><circle cx="12" cy="13" r="3.5" fill="none" stroke="currentColor" stroke-width="1.9"/></svg>',
    smile: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="1.9"/><circle cx="9" cy="10" r="1.2" fill="currentColor"/><circle cx="15" cy="10" r="1.2" fill="currentColor"/><path d="M8 14.5c2.2 2.4 5.8 2.4 8 0" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"/></svg>',
    heart: '<svg viewBox="0 0 24 24"><path d="M12 20s-7.5-4.6-7.5-10.2A4.3 4.3 0 0 1 12 7.3a4.3 4.3 0 0 1 7.5 2.5C19.5 15.4 12 20 12 20z" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round"/></svg>',
    phone: '<svg viewBox="0 0 24 24"><path d="M6.5 3.5h3l1.5 4-2 1.5a11 11 0 0 0 6 6l1.5-2 4 1.5v3a2 2 0 0 1-2 2A16 16 0 0 1 4.5 5.5a2 2 0 0 1 2-2z" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round"/></svg>',
    video: '<svg viewBox="0 0 24 24"><rect x="3" y="6.5" width="12.5" height="11" rx="2.5" fill="none" stroke="currentColor" stroke-width="1.9"/><path d="M15.5 10.5 21 7.5v9l-5.5-3z" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round"/></svg>',
    mic: '<svg viewBox="0 0 24 24"><rect x="9" y="3" width="6" height="11" rx="3" fill="none" stroke="currentColor" stroke-width="1.9"/><path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"/></svg>',
    plane: '<svg viewBox="0 0 24 24"><path d="M21 3 10.5 13.5M21 3l-6.5 18-4-7.5L3 9.5z" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round"/></svg>',
    dots: '<svg viewBox="0 0 24 24"><circle cx="5" cy="12" r="1.7"/><circle cx="12" cy="12" r="1.7"/><circle cx="19" cy="12" r="1.7"/></svg>',
    close: '<svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6 6 18" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></svg>'
  };
  function picks() { return isCustom() ? S.pack.filter(function (p) { return S.packPick.indexOf(p.id) >= 0; }) : S.extras.map(extra).filter(Boolean); }
  function snapchat() {
    var custom = isCustom(), m = custom ? baseMoment() : moment(S.moment), next = custom ? 'join' : 'landing';
    if (!S.snapOpen) {
      var rows = [['Aanya', 'new', 'New Chat', 'now', true], ['Kabir', 'chat', 'Received', '3h'], ['Study group', 'chat', 'Opened', '1d'], ['Meera', 'snap', 'Opened', '2d']];
      return '<div class="sc-inbox"><div class="sc-top"><span class="sc-me">R</span><span class="sc-circ">' + IC.search + '</span><b>Chat</b><span class="sc-circ">' + IC.addf + '</span><span class="sc-circ">' + IC.dots + '</span></div>' +
        '<div class="sc-list">' + rows.map(function (r) {
          return '<button type="button" class="sc-row' + (r[4] ? ' tap' : '') + '"' + (r[4] ? ' data-go="snap"' : ' disabled') + '><span class="sc-av">' + esc(r[0].charAt(0)) + '</span>' +
            '<span class="sc-txt"><b>' + esc(r[0]) + '</b><span class="sc-st ' + r[1] + '"><i></i>' + esc(r[2]) + ' · ' + esc(r[3]) + '</span></span><span class="sc-cam">' + IC.cam + '</span></button>';
        }).join('') + '</div><div class="sc-nav"><i></i><i class="on"></i><i class="big"></i><i></i><i></i></div></div>';
    }
    return '<div class="dm sc-chat"><div class="dm-top"><span class="dm-back">‹</span><span class="sc-av sm">A</span><span class="dm-who"><b>Aanya</b><small>Typing a chat…</small></span>' +
      '<span class="dm-ic">' + IC.phone + '</span><span class="dm-ic">' + IC.video + '</span></div>' +
      '<div class="dm-body"><p class="dm-day">Today 21:04</p><div class="sc-group"><span class="sc-name">AANYA</span><div class="sc-items">' + thread('sc') + '</div></div></div>' +
      '<div class="sc-bar2"><span class="sc-circ">' + IC.cam + '</span><span class="sc-input2">Send a chat</span><span class="dm-ic">' + IC.smile + '</span><span class="dm-ic">' + IC.mic + '</span></div></div>';
  }
  // The same invite as one-to-one messages: her card, her note with the link, any extras, then the hook sticker to tap.
  function thread(kind) {
    var custom = isCustom(), m = custom ? baseMoment() : moment(S.moment), next = custom ? 'join' : 'landing';
    var card = custom ? S.custom.card : m.square, note = custom ? S.custom.message : noteOf(m), hook = custom ? S.custom.gif : m.hook_webp;
    var link = '<button type="button" class="dm-link" data-go="' + next + '"><img alt="" src="' + esc(card) + '"><span><b>' + esc(custom ? D.sheet.custom_tile : m.heading) + '</b>soultied.app</span></button>';
    return '<div class="dm-m text">' + esc(note) + '</div>' + '<div class="dm-m">' + link + '</div>' +
      picks().map(function (x) {
        return '<div class="dm-m"><img class="' + (isCard(x.id) ? 'dm-card' : 'dm-stk') + '" alt="' + esc(x.label) + '" src="' + esc(x.clear || x.src) + '"></div>';
      }).join('') +
      '<div class="dm-m"><button type="button" class="dm-hook tap stk" data-go="' + next + '" aria-label="Tap: ' + esc(m.hook) + '"><img alt="" src="' + esc(hook) + '"><em>' + esc(D.tap_to_join) + '</em></button></div>';
  }
  // Instagram: a direct message from Aanya.
  function instagram() {
    return '<div class="dm ig-dm"><div class="dm-top"><span class="dm-back">‹</span><span class="ig-av">A</span><span class="dm-who"><b>aanya</b><small>Active now</small></span>' +
      '<span class="dm-ic">' + IC.phone + '</span><span class="dm-ic">' + IC.video + '</span></div>' +
      '<div class="dm-body"><div class="ig-prof"><span class="ig-av big">A</span><b>Aanya</b><small>aanya · Instagram</small></div><p class="dm-day">Today 21:04</p>' +
      '<div class="ig-group"><span class="ig-av xs">A</span><div class="ig-items">' + thread('ig') + '</div></div></div>' +
      '<div class="ig-bar2"><span class="ig-camb">' + IC.cam + '</span><span class="ig-input2">Message...</span><span class="dm-ic">' + IC.mic + '</span><span class="dm-ic">' + IC.smile + '</span></div></div>';
  }
  function messages() {
    var custom = isCustom(), m = custom ? baseMoment() : moment(S.moment), next = custom ? 'join' : 'landing';
    return '<div class="imsg"><div class="imsg-top"><span class="imsg-av">A</span><b>Aanya</b></div><div class="imsg-body">' +
      '<p class="imsg-b">' + esc(custom ? S.custom.message : m.note) + '</p>' +
      '<button type="button" class="imsg-link tap" data-go="' + next + '"><img alt="" src="' + esc(custom ? S.custom.card : m.square) + '"><span><b>' + esc(custom ? D.sheet.custom_tile : m.heading) + '</b>soultied.app</span></button>' +
      '</div><div class="imsg-bar"><span>iMessage</span></div></div>';
  }
  function chat() {
    if (S.app === 'snapchat') { return snapchat(); }
    if (S.app === 'instagram') { return instagram(); }
    if (S.app === 'copy') { return messages(); }
    var custom = isCustom(), m = custom ? baseMoment() : moment(S.moment), link = m.links.whatsapp;
    var top = '<div class="wa-top"><span class="glass round">' + WA.back + '</span><span class="wa-avatar">A</span><strong class="wa-name">Aanya</strong>' +
      '<span class="glass pill">' + WA.video + WA.call + WA.more + '</span></div>';
    var bottom = '<div class="wa-bottom"><span class="glass round">' + WA.plus + '</span><span class="glass field">' + WA.sticker + '</span><span class="glass round">' + WA.camera + '</span><span class="wa-mic">' + WA.mic + '</span></div>';
    var body;
    if (custom) {
      body = '<div class="msg in media"><img alt="" src="' + S.custom.card + '"><span class="time">21:04</span></div>' +
        '<div class="msg in"><p>' + esc(S.custom.message) + ' <a>' + esc(shortLink(link)) + '</a></p><span class="time">21:04</span></div>' +
        '<button type="button" class="msg in sticker hookbtn tap" data-go="join"><img alt="Aanya\'s sticker: tap to join" src="' + S.custom.gif + '"><span class="time">21:04</span></button>';
    } else {
      body = '<div class="msg in media"><img alt="" src="' + esc(m.square) + '"><span class="time">21:04</span></div>' +
        '<div class="msg in"><p>' + esc(noteOf(m)) + ' <a>' + esc(shortLink(link)) + '</a></p><span class="time">21:04</span></div>' +
        S.extras.map(extra).filter(Boolean).map(function (x) {
          return '<div class="msg in ' + (isCard(x.id) ? 'media' : 'sticker') + '"><img alt="' + esc(x.label) + '" src="' + esc(x.clear || x.src) + '"><span class="time">21:04</span></div>';
        }).join('') +
        '<button type="button" class="msg in sticker hookbtn tap" data-go="landing"><img alt="Tap: ' + esc(m.hook) + '" src="' + esc(m.hook_webp || m.hook_gif) + '"><span class="time">21:04</span></button>';
    }
    return '<div class="chat wa">' + top + '<div class="chat-body">' + body + '</div>' + bottom + '</div>';
  }
  function landing() {
    var m = moment(S.moment), L = D.landing;
    var sv = function (d) { return '<svg viewBox="0 0 24 24"><path d="' + d + '" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>'; };
    return '<div class="land"><div class="scroll"><div class="site-top"><span class="brand">Soultied</span><span class="site-pill">' + esc(L.free_pill) + '</span></div>' +
      '<div class="hero"><img alt="" src="' + roomSrc(false) + '"><span class="hero-tag">' + esc(m.label) + '</span></div>' +
      '<span class="eyebrow">' + esc(L.eyebrow) + '</span><h2>' + esc(m.heading) + '</h2><p class="lead">' + esc(noteOf(m)) + '</p>' +
      '<ol>' + L.steps.map(function (x, i) { return '<li><b>' + (i + 1) + '</b><span>' + esc(x) + '</span></li>'; }).join('') + '</ol>' +
      '<button type="button" class="go tap" data-go="join">' + esc(m.button) + ' →</button><p class="free">' + esc(L.free) + '</p></div>' +
      '<div class="sf"><div class="sf-addr"><span class="sf-aa">ᴀA</span><span class="sf-url">' + sv('M7 11V8a5 5 0 0 1 10 0v3M6 11h12v9H6z') + esc(L.url) + '</span>' + sv('M20 12a8 8 0 1 1-2.3-5.7M20 4v4h-4') + '</div>' +
      '<div class="sf-tools">' + sv('M15 5l-7 7 7 7') + '<span class="off">' + sv('M9 5l7 7-7 7') + '</span>' + sv('M12 3v12M8 7l4-4 4 4M5 12v8h14v-8') + sv('M4 5h6a2 2 0 0 1 2 2v13a2 2 0 0 0-2-2H4zM20 5h-6a2 2 0 0 0-2 2v13a2 2 0 0 1 2-2h6z') + sv('M8 8h12v12H8zM4 16V4h12') + '</div></div></div>';
  }
  function rohanHome() {
    return app('<div class="s-hometop"><div><h1 class="s-h1">' + esc(H.title) + '</h1><p class="s-sub">' + esc(D.joined_toast) + '</p></div></div>' +
      '<div class="s-room" style="height:86cqw"><img alt="" src="' + roomSrc(true) + '"><div class="burst" id="burst-r"></div></div>' +
      '<div class="s-card first"><h3>' + esc(F().title) + '</h3><p>' + esc(F().invite) + '</p>' +
      '<button type="button" class="s-btn tap" data-go="start">' + esc(F().button) + ' →</button></div>', true);
  }


  // ---------- watching together: the TV plays on both screens and they talk under it ----------
  var RM = W.room;
  function roomTray() {
    var st = curSet(), watchSet = st ? st.stickers : (SETS['watch-cosy'] ? SETS['watch-cosy'].stickers : []);
    var list = [].concat(watchSet, ACT.extras.watch || []);
    return { stickers: list, faces: S.pack };
  }
  function msgHtml(m, side) {
    var mine = m.from === side, who = m.from === 'a' ? 'Aanya' : 'Rohan';
    return '<div class="wr-msg ' + (mine ? 'me' : 'them') + (m.src ? ' stk' : '') + '">' + (mine ? '' : '<b>' + esc(who) + '</b>') +
      (m.src ? '<img alt="" src="' + esc(m.src) + '">' : '<p>' + esc(m.text) + '</p>') + '</div>';
  }
  function watchRoom(side, desk) {
    var tray = roomTray(), f = F();
    var screen = '<div class="watch2" id="watch-' + side + '">' + (S.sub === 'count' ? '<span class="count">' + S.count + '</span>' : '') +
      '<video muted playsinline loop preload="auto" src="generated/kit/room-clip.mp4"></video></div>';
    var lines = '<div class="wr-lines">' + RM.lines.map(function (t, i) { return '<button type="button" data-wline="' + i + '" data-side="' + side + '">' + esc(t) + '</button>'; }).join('') + '</div>';
    function strip(items) { return items.map(function (x) { return '<button type="button" data-wstk="' + esc(x.id) + '" data-side="' + side + '"><img alt="' + esc(x.label) + '" src="' + esc(x.clear || x.src) + '"></button>'; }).join(''); }
    var stickers = '<div class="wr-tray">' + (tray.faces.length ? '<span>' + esc(RM.faces_title) + '</span><div class="wr-strip">' + strip(tray.faces) + '</div>' : '') +
      '<span>' + esc(RM.stickers_title) + '</span><div class="wr-strip">' + strip(tray.stickers) + '</div></div>';
    var input = '<div class="wr-say"><input id="wr-in-' + side + '" data-side="' + side + '" autocomplete="off" placeholder="' + esc(RM.say) + '"><button type="button" data-wsend="' + side + '">' + esc(RM.send) + '</button></div>';
    var done = '<button type="button" class="' + (desk ? 'st-btn' : 's-btn') + ' wr-done" data-go="wdone" data-side="' + side + '">' + esc(RM.done) + ' →</button>';
    var thread = '<div class="wr-thread" id="wr-thread-' + side + '">' + S.wchat.map(function (m) { return msgHtml(m, side); }).join('') + '</div>';
    return '<div class="wr' + (desk ? ' desk' : '') + '" data-room="' + side + '">' + screen + '<div class="s-live wr-live"><i></i>' + esc(S.sub === 'play' ? RM.live : f.waiting) + '</div>' +
      '<div class="wr-chat">' + thread + lines + stickers + input + done + '</div></div>';
  }
  function roomStage() {                                  // who should act next, for the guide marks
    var r = S.wchat.some(function (m) { return m.from === 'r'; }), a = S.wchat.some(function (m) { return m.from === 'a'; });
    return !r ? 'rohan' : !a ? 'aanya' : 'done';
  }
  function syncRoom() {
    var stage = roomStage();
    ['a', 'r'].forEach(function (side) {
      var room = $('pa').parentNode.parentNode.querySelector('[data-room="' + side + '"]') || document.querySelector('[data-room="' + side + '"]');
      if (!room) { return; }
      var th = room.querySelector('.wr-thread'); th.innerHTML = S.wchat.map(function (m) { return msgHtml(m, side); }).join(''); th.scrollTop = th.scrollHeight;
      room.querySelectorAll('.tap').forEach(function (b) { b.classList.remove('tap'); });
      var mark = stage === 'rohan' && side === 'r' ? room.querySelector('[data-wline]') : stage === 'aanya' && side === 'a' ? room.querySelector('[data-wstk]') : stage === 'done' && side === 'r' ? room.querySelector('.wr-done') : null;
      if (mark && S.sub === 'play') { mark.classList.add('tap'); }
      room.querySelector('.wr-done').classList.toggle('show', stage === 'done');
    });
    hint();
  }
  function wsay(side, msg) {
    msg.from = side; S.wchat.push(msg); if (S.wchat.length > 40) { S.wchat.shift(); }
    if (msg.src) {                                       // a sticker also floats across both TVs
      document.querySelectorAll('.watch2').forEach(function (w) {
        var sp = document.createElement('span'); sp.className = 'float stk'; sp.style.left = (12 + Math.random() * 60) + '%';
        sp.innerHTML = '<img alt="" src="' + esc(msg.src) + '"><em>' + (side === 'a' ? 'Aanya' : 'Rohan') + '</em>'; w.appendChild(sp); setTimeout(function () { sp.remove(); }, 2300);
      });
    }
    syncRoom();
  }
  // ---------- the first moment, on both phones ----------
  function together(side) {
    var f = F(), k = firstKey(), mine = side === 'a' ? 'Aanya' : 'Rohan', head = '<div class="s-head"><span class="s-eyebrow">' + esc(D.steps[3]) + '</span><h1 class="s-h1" style="margin-top:1cqw">' + esc(f.title) + '</h1></div>';
    if (S.state === 'end') {
      return app(head + '<div class="s-card endcard"><h3>' + esc(f.end) + '</h3><button type="button" class="s-btn' + tap(side === 'r') + '" data-go="day2">' + esc(f.next) + ' →</button></div>' + (side === 'a' ? week() : ''));
    }
    if (k === 'movie') {
      return app(head + watchRoom(side, false));
      var screen = '<div class="watch2" id="watch-' + side + '">' + (S.sub === 'count' ? '<span class="count">' + S.count + '</span>' : '') +
        '<video muted playsinline preload="auto" src="generated/kit/room-clip.mp4"></video></div>';
      var reacts = '<div class="reacts">' + [['heart', 'Love'], ['star', 'Wow'], ['mug', 'Snack'], ['hearts', 'Us']].map(function (r) {
        return '<button type="button" data-react="' + r[0] + '" data-from="' + mine + '">' + pix(r[0]) + esc(r[1]) + '</button>';
      }).join('') + '</div>';
      return app(head + screen + '<div class="s-live"><i></i>' + esc(S.sub === 'play' ? f.playing : f.waiting) + '</div>' + reacts + '<div id="lines-' + side + '" style="display:flex;flex-direction:column;gap:2cqw"></div>');
    }
    if (k === 'letter') {
      var opts = f.options.map(function (o, i) {
        var cls = (S.rohanPick === i && side === 'r') || (S.aanyaPick === i && side === 'a') ? 'mine' : '';
        if (S.sub === 'reveal' && ((side === 'a' && S.rohanPick === i) || (side === 'r' && S.aanyaPick === i))) { cls += ' theirs'; }
        var myTurn = (side === 'r' && S.rohanPick === null) || (side === 'a' && S.rohanPick !== null && S.aanyaPick === null);
        return '<button type="button" data-pick="' + i + '" data-side="' + side + '" class="' + cls + tap(myTurn && i === 0) + '"' + (myTurn ? '' : ' disabled') + '>' + esc(o) + '</button>';
      }).join('');
      var result = '';
      if (S.sub === 'reveal') {
        result = '<p class="bubble"><b>' + esc(f.title) + '</b>' + esc(S.rohanPick === S.aanyaPick ? f.match.replace('{pick}', f.options[S.rohanPick]) :
          f.differ.replace('{his}', f.options[S.rohanPick]).replace('{hers}', f.options[S.aanyaPick])) + '</p>';
      } else if ((side === 'a' && S.rohanPick === null) || (side === 'r' && S.rohanPick !== null)) {
        result = '<p class="first wait" style="margin:0">' + esc(side === 'a' ? f.waiting : D.first.game.their_move.replace('Rohan', 'Aanya')) + '</p>';
      }
      return app(head + '<div class="s-card"><h3 style="margin:0 0 2.4cqw;font:600 4.2cqw var(--pixel)">' + esc(f.question) + '</h3><div class="opts">' + opts + '</div></div>' + result);
    }
    if (k === 'game') {
      var myTurnG = (side === 'r' && S.turn === 'r') || (side === 'a' && S.turn === 'a');
      var cells = S.jar.map(function (c, i) {
        var free = !c && myTurnG;
        return '<button type="button" data-cell="' + i + '" data-side="' + side + '" class="' + (c || '') + tap(free && i === 0) + '"' + (free ? '' : ' disabled') + '>' + (c ? pix('firefly') : '') + '</button>';
      }).join('');
      var who = S.turn === 'r' ? (side === 'r' ? D.first.game.your_move.replace('Aanya', 'Rohan') : D.first.game.their_move) : (side === 'a' ? D.first.game.your_move : D.first.game.their_move.replace('Rohan', 'Aanya'));
      return app(head + '<div class="jar">' + cells + '</div><div class="s-live"><i></i>' + esc(who) + '</div>');
    }
    return app(head + '<div class="s-card first"><p>' + esc(f.invite) + '</p></div><div id="lines-' + side + '" style="display:flex;flex-direction:column;gap:2cqw"></div>');
  }

  // ---------- day two ----------
  function day2open(side) {
    var w = D.day2, head = '<div class="s-head"><span class="s-eyebrow">' + esc(window.APP.letters.title) + '</span><h1 class="s-h1" style="margin-top:1cqw">' + esc(w.letter_title) + '</h1>' +
      '<p class="s-sub">' + esc(w.letter_note) + '</p></div>';
    var opts = w.options.map(function (o, i) {
      var cls = S.dayPick === i ? 'mine' : (S.state === 'answered' && i === 1 ? 'theirs' : '');
      return '<button type="button" data-day="' + i + '" class="' + cls + tap(S.state === 'day2open' && i === 0) + '"' + (S.state === 'day2open' ? '' : ' disabled') + '>' + esc(o) + '</button>';
    }).join('');
    var reveal = S.state === 'answered' ? '<p class="bubble"><b>Aanya</b>' + esc(w.reveal.replace('{hers}', w.options[1])) + '</p>' : '';
    return app(head + '<div class="s-card"><h3 style="margin:0 0 2.4cqw;font:600 4cqw var(--pixel)">' + esc(w.question) + '</h3><div class="opts">' + opts + '</div></div>' + reveal);
  }

  // ---------- desktop view (desktop.html): two Mac screens, same journey ----------
  function dkDate(morning) {
    var p = (morning ? D.lock_date2 : D.lock_date).replace(',', '').split(' ');
    return p[0].slice(0, 3) + ' ' + p[1] + ' ' + p[2].slice(0, 3) + ' ' + (morning ? D.lock_time2 : D.lock_time);
  }
  var DKI = {
    wifi: '<svg viewBox="0 0 24 24"><path d="M2.5 9a14 14 0 0 1 19 0M5.5 12.5a9.5 9.5 0 0 1 13 0M8.6 16a5 5 0 0 1 6.8 0" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/><circle cx="12" cy="19.3" r="1.6" fill="currentColor"/></svg>',
    batt: '<svg viewBox="0 0 30 24"><rect x="1.5" y="6" width="23" height="12" rx="3.5" fill="none" stroke="currentColor" stroke-width="1.6"/><rect x="4" y="8.5" width="15" height="7" rx="1.6" fill="currentColor"/><path d="M27 10v4" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>',
    search: '<svg viewBox="0 0 24 24"><circle cx="10.5" cy="10.5" r="6.5" fill="none" stroke="currentColor" stroke-width="2.2"/><path d="M15.5 15.5l5 5" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg>',
    lock: '<svg viewBox="0 0 24 24"><path d="M7 11V8a5 5 0 0 1 10 0v3M5.5 11h13v9.5h-13z" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round"/></svg>',
    side: '<svg viewBox="0 0 24 24"><rect x="3" y="5" width="18" height="14" rx="2.5" fill="none" stroke="currentColor" stroke-width="1.9"/><path d="M9 5v14" stroke="currentColor" stroke-width="1.9"/></svg>',
    share: '<svg viewBox="0 0 24 24"><path d="M12 3v12M8 7l4-4 4 4M5 12v8h14v-8" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    plus: '<svg viewBox="0 0 24 24"><path d="M12 5v14M5 12h14" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>',
    tabs: '<svg viewBox="0 0 24 24"><path d="M8 8h12v12H8zM4 16V4h12" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round"/></svg>',
    compass: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M15.5 8.5 13 13l-4.5 2.5L11 11z" fill="currentColor"/></svg>',
    folder: '<svg viewBox="0 0 24 24"><path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" fill="currentColor"/></svg>',
    note: '<svg viewBox="0 0 24 24"><path d="M6 3h12v18H6zM9 8h6M9 12h6M9 16h4" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>',
    music: '<svg viewBox="0 0 24 24"><path d="M9 18V6l10-2v12" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round"/><circle cx="7" cy="18" r="2.5" fill="currentColor"/><circle cx="17" cy="16" r="2.5" fill="currentColor"/></svg>',
    cal: '<svg viewBox="0 0 24 24"><rect x="3.5" y="5" width="17" height="15" rx="2.5" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M3.5 10h17M8 3v4M16 3v4" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>',
    emoji: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="1.8"/><circle cx="9" cy="10" r="1.2" fill="currentColor"/><circle cx="15" cy="10" r="1.2" fill="currentColor"/><path d="M8 14.5c2.2 2.4 5.8 2.4 8 0" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>'
  };
  var DK_FOCUS = { alone: 'a', sheet: 'a', sent: 'r', chat: 'r', landing: 'r', joining: 'r', together: 'r', first: 'half', end: 'half', day2: 'r', day2open: 'r', answered: 'r' };
  function dkMenu(appName, morning) {
    return '<div class="mb"><b>' + esc(appName) + '</b>' + D.desktop.menu.map(function (x) { return '<span>' + esc(x) + '</span>'; }).join('') +
      '<span class="mb-r">' + DKI.batt + DKI.wifi + DKI.search + '<time>' + esc(dkDate(morning)) + '</time></span></div>';
  }
  function dkDock(side, active) {
    var items = [['finder', DKI.folder], ['safari', DKI.compass], ['copy', APPIC.messages], ['whatsapp', APPIC.whatsapp], ['instagram', APPIC.instagram], ['snapchat', APPIC.snapchat], ['music', DKI.music], ['cal', DKI.cal], ['notes', DKI.note]];
    return '<div class="dock">' + items.map(function (it) {
      return '<span class="dk-ic ' + it[0] + (it[0] === active ? ' run' : '') + '">' + it[1] + '</span>';
    }).join('') + '</div>';
  }
  function dkWin(kind, title, url, body, cls) {
    var bar = kind === 'safari'
      ? '<div class="w-bar"><span class="lights"><i></i><i></i><i></i></span><span class="w-btn">' + DKI.side + '</span><span class="w-nav">‹<em>›</em></span>' +
        '<span class="w-addr">' + DKI.lock + esc(url) + '</span><span class="w-btn">' + DKI.share + '</span><span class="w-btn">' + DKI.plus + '</span><span class="w-btn">' + DKI.tabs + '</span></div>'
      : '<div class="w-bar app"><span class="lights"><i></i><i></i><i></i></span><span class="w-title">' + esc(title) + '</span></div>';
    return '<div class="w ' + (cls || '') + '">' + bar + '<div class="w-body">' + body + '</div></div>';
  }
  function dkScreen(side, label, what, inner, morning, menuApp) {
    return '<div class="ac-label"><span><b>' + esc(label) + '</b> · <i>' + esc(what) + '</i></span></div>' +
      '<div class="dk-screen"><div class="dk-wall ' + side + (morning ? ' morning' : '') + '"></div>' + dkMenu(menuApp, morning) + inner + '</div>';
  }
  // ---------- Soultied as a website (desktop) ----------
  function SI() { return D.desktop.site; }
  function dNav(side) {
    var s = S.state, k = firstKey(), joined = side === 'r' || STEP_OF[s] >= 2;
    var tab = (s === 'day2open' || s === 'answered') ? 1 : (s === 'first' || s === 'end') ? (k === 'movie' ? 2 : (k === 'game' || k === 'letter') ? 3 : 0) : (s === 'sheet' ? -1 : 0);
    if (side === 'a' && s === 'alone' && S.page === 'play') { tab = 3; }
    if (side === 'a' && s === 'alone' && S.page === 'watch') { tab = 2; }
    if (side === 'a' && (s === 'alone' && S.page === 'detail' || s === 'sheet' && S.share)) { tab = isWatch() ? 2 : 3; }
    return '<header class="st-nav"><span class="st-logo">' + pix('hearts') + 'Soultied</span><nav>' + ['home', 'letters', 'watch', 'play', 'us'].map(function (key, i) {
      var nav = side === 'a' && (key === 'home' || key === 'play' || key === 'watch') ? ' data-nav="' + key + '"' : '';
      var el = nav ? 'button type="button"' : 'span';
      return '<' + el + ' class="' + (i === tab ? 'on' : '') + (nav ? ' link' : '') + '"' + nav + '>' + pix(['home', 'letter', 'tv', 'play', 'hearts'][i]) + esc(window.APP.nav[key]) + '</' + el.split(' ')[0] + '>';
    }).join('') + '</nav><span class="st-right"><span class="st-coins">' + pix('coin') + esc(H.coins) + '</span><span class="st-avs"><i class="a">A</i><i class="r' + (joined ? '' : ' empty') + '">' + (joined ? 'R' : '+') + '</i></span></span></header>';
  }
  function dPage(side, body) {
    return '<div class="site">' + dNav(side) + '<main class="st-page">' + body + '</main><footer class="st-foot">' + esc(SI().footer) + '</footer></div>';
  }
  function dRoom(together, side) {
    return '<div class="st-room"><img alt="" src="' + roomSrc(together) + '"><div class="st-cap"><span class="st-live"><i></i>' + esc(SI().live) + '</span>' +
      '<h1>' + esc(H.title) + '</h1><p>' + esc(together ? H.days.replace(/^\d+/, '1').replace('days', 'day') : H.day_one) + '</p></div>' +
      (together ? '' : '<span class="st-seat">' + esc(H.partner) + '</span>') + '<div class="burst" id="burst-' + side + '"></div></div>';
  }
  function dSteps(level) {
    var st = D.status, rows = [[st.sent, 1], [st.delivered, 2], [level >= 4 ? st.opened : st.looking, level >= 3 ? 3 : 9], [st.joined, 5]];
    return '<ol class="st-steps">' + rows.map(function (r, i) {
      var cls = i === 2 && level === 3 ? 'live' : (level >= r[1] && r[1] !== 9 ? 'ok' : '');
      return '<li class="' + cls + '"><i>' + (cls === 'ok' ? '✓' : '') + '</i>' + esc(r[0]) + '</li>';
    }).join('') + '</ol>';
  }
  function dWeek() {
    var w = D.day2;
    return '<div class="st-card"><span class="st-eye">' + esc(w.week_title) + '</span><ol class="st-steps">' + w.week.map(function (item, i) {
      var cls = i < S.weekDone ? 'ok' : (i === S.weekDone && S.state === 'day2open' ? 'live' : '');
      return '<li class="' + cls + '"><i>' + (cls === 'ok' ? '✓' : '') + '</i>' + esc(cls === 'live' ? w.answering : item) + '</li>';
    }).join('') + '</ol></div>';
  }
  function dMoments(clickable) {
    return '<div class="st-moms">' + ACT.moments.map(function (x) {
      return '<button type="button" class="st-mom' + (x.key === S.moment ? ' on' : '') + '"' + (clickable ? ' data-pickmoment="' + esc(x.key) + '"' : ' disabled') + '>' +
        '<span class="st-pic"><img alt="" src="' + esc(x.hook_png) + '"></span><b>' + esc(x.label) + '</b><span>' + esc(x.heading) + '</span></button>';
    }).join('') + '</div>';
  }
  function dHome(side) {
    var s = S.state, tog = side === 'r' || STEP_OF[s] >= 2, right;
    if (side === 'r') {
      right = '<div class="st-card hl"><span class="st-eye">' + esc(D.joined_toast) + '</span><h3>' + esc(F().title) + '</h3><p>' + esc(F().invite) + '</p>' +
        '<button type="button" class="st-btn tap" data-go="start">' + esc(F().button) + ' →</button></div><div class="st-card"><p class="st-soft">' + esc(SI().together_note) + '</p></div>';
    } else if (s === 'alone') {
      right = '<div class="st-card hl"><span class="st-eye">' + esc(H.partner) + '</span><h3>' + esc(H.seat_title) + '</h3><p>' + esc(H.seat_note) + '</p>' +
        '<button type="button" class="st-btn tap" data-go="sheet">' + esc(H.invite) + ' →</button></div>';
    } else if (s === 'sent' || s === 'chat' || s === 'landing' || s === 'joining') {
      right = '<div class="st-card"><span class="st-eye">' + esc(SI().sent_title) + '</span>' + dSteps(s === 'sent' || s === 'chat' ? 2 : 3) + '</div>';
    } else if (s === 'together') {
      right = '<div class="st-banner">' + pix('hearts') + esc(D.partner_joined) + '</div><div class="st-card"><span class="st-eye">' + esc(F().title) + '</span><p class="st-wait"><i></i>' + esc(F().waiting) + '</p></div>';
    } else {
      right = dWeek();
    }
    return dPage(side, '<section class="st-hero">' + dRoom(tog, side) + '<div class="st-side">' + right + '</div></section>' +
      '<section><div class="st-h"><h2>' + esc(SI().moments_title) + '</h2><p>' + esc(SI().moments_note) + '</p></div>' + dMoments(side === 'a' && s === 'alone') + '</section>');
  }
  function dGameCard(x) {
    return '<button type="button" class="st-game" data-pickmoment="' + esc(x.key) + '"><span class="st-pic gtile" style="background:' + esc(x.tint) + '">' + pix(x.icon) + (x.plus ? '<i class="flag">' + esc(window.APP.play.plus) + '</i>' : '') + '</span>' +
      '<span class="st-gt"><em>' + modeTag(x) + '</em><b>' + esc(x.label) + '</b><span>' + esc(x.note) + '</span><u>' + esc(G.invite) + ' →</u></span></button>';
  }
  function dDetail() {
    var b = detailBits(), m = b.m;
    return dPage('a', '<button type="button" class="st-back" data-go="back">‹ ' + esc(SH['back_' + backTo()]) + '</button>' +
      '<section class="st-gd"><div class="st-gdhero" style="background:' + esc(m.tint) + '"><img alt="" src="' + esc(m.hook_gif) + '">' + (m.plus ? '<i class="flag">' + esc(window.APP.play.plus) + '</i>' : '') + '</div>' +
      '<div class="st-gdinfo"><span class="st-gt"><em>' + modeTag(m) + '</em></span><h2>' + esc(m.label) + '</h2><p class="st-lead">' + esc(b.w.about || m.line) + '</p>' +
      '<span class="st-eye">' + esc(SH.how) + '</span><ol class="gd-steps">' + b.steps + '</ol>' +
      '<div class="gd-gets"><span class="gd-pile">' + b.teaser + '</span><span>' + esc(SH.gets_note) + '</span></div>' +
      '<div class="st-gdbtns"><button type="button" class="st-btn" data-go="share">' + esc(SH.share_invite) + ' →</button>' +
      '<button type="button" class="st-btn ghost" data-go="sharelink">' + esc(SH.share_link) + '</button></div>' +
      '<p class="gd-copied' + (S.copied ? ' on' : '') + '">' + esc(SH.copied) + ' <u>' + esc(b.link) + '</u></p></div></section>');
  }
  function dWatch() {
    return dPage('a', '<div class="st-h"><span class="st-eye">' + esc(W.eyebrow) + '</span><h2>' + esc(W.title) + '</h2></div>' + watchTop(true) +
      '<section><div class="st-h"><h2>' + esc(W.picks_title) + '</h2><p>' + esc(W.tonight_note) + '</p></div><div class="st-games">' + ACT.watch.map(dGameCard).join('') + '</div></section>' +
      '<section><button type="button" class="st-card hl st-gcustom" data-pickmoment="custom-watch"><span class="spark">✦</span><span><span class="st-eye">' + esc(W.custom_tile) + '</span><h3>' + esc(W.custom_title) + '</h3><p>' + esc(W.custom_note) + '</p></span><span class="st-btn">' + esc(D.sheet.make) + ' ✦</span></button></section>');
  }
  function dPlay() {
    function group(mode) {
      return '<section><div class="st-h"><h2>' + esc(G[mode]) + '</h2><p>' + esc(G[mode + '_note']) + '</p></div><div class="st-games">' +
        ACT.games.filter(function (x) { return x.mode === mode; }).map(dGameCard).join('') + '</div></section>';
    }
    return dPage('a', '<div class="st-h"><span class="st-eye">' + esc(G.eyebrow) + '</span><h2>' + esc(G.title) + '</h2><p>' + esc(G.lead) + '</p></div>' +
      group('anytime') + group('live') +
      '<section><button type="button" class="st-card hl st-gcustom" data-pickmoment="custom-game"><span class="spark">✦</span><span><span class="st-eye">' + esc(G.custom_tile) + '</span><h3>' + esc(G.custom_title) + '</h3><p>' + esc(G.custom_note) + '</p></span><span class="st-btn">' + esc(D.sheet.make) + ' ✦</span></button></section>');
  }
  function dLibrary() {
    var L = D.library, E = ACT.extras, tabs = libTabs();
    var tab = S.libTab || libFirst();
    return '<button type="button" class="st-scrim' + (S.libOpen ? ' opening' : '') + '" data-go="libclose" aria-label="Close"></button><div class="st-modal' + (S.libOpen ? ' opening' : '') + '" role="dialog"><div class="st-mhead"><div><span class="st-eye">' + esc(L.eyebrow) + '</span><h3>' + esc(L.title) + '</h3></div>' +
      '<span class="st-count">' + esc(L.count.replace('{n}', S.extras.length)) + '</span><button type="button" class="st-btn" data-go="libclose">' + esc(L.done) + '</button></div>' +
      '<div class="st-tabs">' + tabs.map(function (t) { return '<button type="button" data-libtab="' + t[0] + '" class="' + (t[0] === tab ? 'on' : '') + '">' + esc(t[2] || L.tabs[t[0]]) + '<small>' + t[1].length + '</small></button>'; }).join('') + '</div>' +
      '<div class="st-panes">' + tabs.map(function (t) {
        return '<div class="st-lgrid' + (t[0] === tab ? ' on' : '') + '" data-pane="' + t[0] + '">' + (t[1].length ? t[1].map(function (x) {
          return '<button type="button" data-extra="' + esc(x.id) + '" class="' + (S.extras.indexOf(x.id) >= 0 ? 'on' : '') + '"><span class="st-pic"><img decoding="async" alt="" src="' + esc(x.src) + '"></span><span>' + esc(x.label) + '</span></button>';
        }).join('') : '<a class="st-empty" href="studio.html">' + esc(L.empty) + '</a>') + '</div>';
      }).join('') + '</div></div>';
  }
  function dMaker() {
    var sh = D.sheet, c = S.custom, mw = makerWords();
    var chips = mw.chips.map(function (t) { return '<button type="button" class="st-chip" data-chip="' + esc(t) + '">' + esc(t.split(',')[0]) + '</button>'; }).join('');
    function slot(i, name) {
      var p = S.photos[i];
      return '<label class="st-slot' + (p ? ' has' : '') + '">' + (p ? '<img alt="" src="' + esc(p.src) + '">' : '<span>＋</span>') + '<em>' + esc(name) + '</em><input type="file" accept="image/*" data-photo="' + i + '" hidden></label>';
    }
    var left = '<div class="st-card"><span class="st-eye">' + esc(mw.title) + '</span><p class="st-soft">' + esc(mw.note) + '</p>' +
      '<label class="st-label" for="mk-prompt">' + esc(sh.prompt_label) + '</label><input id="mk-prompt" class="st-input" type="text" value="' + esc(S.prompt) + '"><div class="st-chips">' + chips + '</div>' +
      couplePhoto(true) +
      '<button type="button" class="st-btn wide' + tap(!c && !S.faces) + '" data-go="make">' + esc(S.making ? sh.making : sh.make) + ' ✦</button>' + faceBlock(true) + '<p class="st-fine">🔒 ' + esc(sh.privacy) + '</p></div>';
    var right = c && !c.fromFaces ? '<div class="st-card made"><span class="st-eye">' + esc(SI().result_title) + '</span><div class="st-made"><div class="st-stage"><img alt="" src="' + c.gif + '"></div><img class="st-mcard" alt="" src="' + c.card + '"></div>' +
      '<p class="st-quote">“' + esc(c.message) + '”</p><button type="button" class="st-chip" data-go="remake">' + esc(sh.remake) + '</button></div>' : '';
    return [left, right];
  }
  function dSheet() {
    var sh = D.sheet, custom = isCustom(), m = custom ? null : moment(S.moment);
    var tiles = isWatch()
      ? ACT.watch.map(function (x) {
          return '<button type="button" data-moment="' + esc(x.key) + '" class="st-mom' + (x.key === S.moment ? ' on' : '') + '"><span class="st-pic"><img alt="" src="' + esc(x.hook_png) + '"></span><b>' + esc(x.label) + '</b></button>';
        }).join('') + '<button type="button" data-moment="custom-watch" class="st-mom custom' + (S.moment === 'custom-watch' ? ' on' : '') + '"><span class="st-pic"><span class="spark">✦</span></span><b>' + esc(W.custom_tile) + '</b><span>' + esc(W.custom_hint) + '</span></button>'
      : isGame()
      ? ACT.games.map(function (x) {
          return '<button type="button" data-moment="' + esc(x.key) + '" class="st-mom' + (x.key === S.moment ? ' on' : '') + '"><span class="st-pic"><img alt="" src="' + esc(x.hook_png) + '"></span><b>' + esc(x.label) + '</b><span>' + modeTag(x) + '</span></button>';
        }).join('') + '<button type="button" data-moment="custom-game" class="st-mom custom' + (S.moment === 'custom-game' ? ' on' : '') + '"><span class="st-pic"><span class="spark">✦</span></span><b>' + esc(G.custom_tile) + '</b><span>' + esc(G.custom_hint) + '</span></button>'
      : ACT.moments.map(function (x) {
          return '<button type="button" data-moment="' + esc(x.key) + '" class="st-mom' + (x.key === S.moment ? ' on' : '') + '"><span class="st-pic"><img alt="" src="' + esc(x.hook_png) + '"></span><b>' + esc(x.label) + '</b></button>';
        }).join('') + '<button type="button" data-moment="custom" class="st-mom custom' + (S.moment === 'custom' ? ' on' : '') + '"><span class="st-pic"><span class="spark">✦</span></span><b>' + esc(sh.custom_tile) + '</b></button>';
    var left, extraRight = '';
    if (S.share && curSet()) {
      var sb = shareBody();
      left = '<div class="st-card"><span class="st-eye">' + esc(SH.pick_msg) + '</span>' + sb.msgs + '</div>' +
        '<div class="st-card"><div class="st-row"><span class="st-eye">' + esc(SH.stickers) + '</span><small>' + esc(SH.stickers_note) + '</small></div>' + sb.stickers + ownMaker() + '</div>' +
        '<div class="st-card"><div class="st-row"><span class="st-eye">' + esc(SH.cards) + '</span><small>' + esc(SH.cards_note) + '</small></div>' + sb.cards + '</div>';
      extraRight = '<div class="st-card"><span class="st-eye">' + esc(sh.preview) + '</span><div class="st-prev"><img alt="" src="' + esc(m.square) + '"><div><p class="pnote">' + esc(noteOf(m)) + '</p><u>' + esc(shortLink(m.links.whatsapp)) + '</u>' +
        '<div class="st-pextras">' + picks().map(function (x) { return '<img alt="" src="' + esc(x.clear || x.src) + '">'; }).join('') + '<img alt="" src="' + esc(m.hook_gif) + '"></div></div></div></div>';
      return dPage('a', '<button type="button" class="st-back" data-go="detail">‹ ' + esc(m.label) + '</button><section><div class="st-h"><span class="st-eye">' + esc(sh.eyebrow) + '</span><h2>' + esc(SH.title.replace('{name}', m.label)) + '</h2></div></section>' +
        '<section class="st-two"><div class="st-col">' + left + '</div><div class="st-col">' + extraRight + dSend() + '</div></section>') + (S.lib ? dLibrary() : '');
    }
    if (custom) { var mk = dMaker(); left = mk[0]; extraRight = mk[1]; }
    else {
      var row = rowIds(6);
      left = '<div class="st-card"><div class="st-row"><span class="st-eye">' + esc(isGame() ? G.extras : isWatch() ? W.extras : sh.extras) + '</span><small>' + esc(SI().sweet_note) + '</small></div><div class="st-xtr">' + row.map(extra).filter(Boolean).map(function (x) {
        return '<button type="button" data-extra="' + esc(x.id) + '" class="' + (S.extras.indexOf(x.id) >= 0 ? 'on' : '') + '" title="' + esc(x.label) + '"><img alt="' + esc(x.label) + '" src="' + esc(x.src) + '"></button>';
      }).join('') + '<button type="button" class="more" data-go="lib">＋<span>' + esc(SI().library_open) + '</span></button></div>' + ownMaker() + '</div>' +
        '<div class="st-card"><span class="st-eye">' + esc(sh.preview) + '</span><div class="st-prev"><img alt="" src="' + esc(m.square) + '"><div><p>' + esc(noteOf(m)) + '</p><u>' + esc(shortLink(m.links.whatsapp)) + '</u>' +
        '<div class="st-pextras">' + picks().map(function (x) { return '<img alt="" src="' + esc(x.clear || x.src) + '">'; }).join('') + '<img alt="" src="' + esc(m.hook_gif) + '"></div></div></div></div>';
    }
    var send = dSend();
    return dPage('a', '<section><div class="st-h st-hrow"><div><span class="st-eye">' + esc(sh.eyebrow) + '</span><h2>' + esc(isGame() ? G.title : isWatch() ? W.title : sh.moment) + '</h2></div>' + kindTabs('st-kinds') + '</div><div class="st-moms ' + (isGame() ? 'games' : 'six') + '">' + tiles + '</div></section>' +
      '<section class="st-two"><div class="st-col">' + left + '</div><div class="st-col">' + extraRight + send + '</div></section>') + (S.lib ? dLibrary() : '');
  }
  function dSend() {
    var sh = D.sheet, ready = !isCustom() || S.custom;
    return '<div class="st-card send"><span class="st-eye">' + esc(sh.via) + '</span><div class="via">' + Object.keys(ACT.apps).map(function (k) {
      return '<button type="button" data-app="' + k + '" class="' + k + (k === S.app ? ' on' : '') + '" aria-label="' + esc(ACT.apps[k]) + '" title="' + esc(ACT.apps[k]) + '"><i class="appic">' + APPIC[k] + '</i></button>';
    }).join('') + '</div><p class="st-soft how">' + esc(ACT.how[S.app] || '') + '</p>' +
      '<button type="button" class="st-btn wide' + tap(ready) + '" data-go="send"' + (ready ? '' : ' disabled') + '>' + esc(sh.send) + ' →</button><p class="st-fine">' + esc(SI().invite_note) + '</p></div>';
  }
  function dTogether(side) {
    var f = F(), k = firstKey(), mine = side === 'a' ? 'Aanya' : 'Rohan';
    var head = '<div class="st-h"><span class="st-eye">' + esc(D.steps[3]) + '</span><h2>' + esc(f.title) + '</h2></div>';
    var lines = '<div class="st-lines" id="lines-' + side + '"></div>';
    var body;
    if (S.state === 'end') {
      body = '<section class="st-hero">' + dRoom(true, side) + '<div class="st-side"><div class="st-card hl end"><span class="st-eye">' + esc(f.title) + '</span><h3>' + esc(f.end) + '</h3>' + (side === 'r' ? '<button type="button" class="st-btn tap" data-go="day2">' + esc(f.next) + ' →</button>' : '') + '</div>' + (side === 'a' ? dWeek() : '<div class="st-card"><p class="st-soft">' + esc(SI().together_note) + '</p></div>') + '</div></section>';
    } else if (k === 'movie') {
      body = watchRoom(side, true);
    } else if (k === 'movie-old') {
      body = '<section class="st-watch"><div class="watch2" id="watch-' + side + '">' + (S.sub === 'count' ? '<span class="count">' + S.count + '</span>' : '') +
        '<video muted playsinline preload="auto" src="generated/kit/room-clip.mp4"></video></div><aside class="st-card"><p class="st-wait' + (S.sub === 'play' ? ' on' : '') + '"><i></i>' + esc(S.sub === 'play' ? f.playing : f.waiting) + '</p>' +
        '<div class="st-reacts">' + [['heart', 'Love'], ['star', 'Wow'], ['mug', 'Snack'], ['hearts', 'Us']].map(function (r) {
          return '<button type="button" data-react="' + r[0] + '" data-from="' + mine + '">' + pix(r[0]) + esc(r[1]) + '</button>';
        }).join('') + '</div>' + lines + '</aside></section>';
    } else if (k === 'letter') {
      var opts = f.options.map(function (o, i) {
        var cls = (S.rohanPick === i && side === 'r') || (S.aanyaPick === i && side === 'a') ? 'mine' : '';
        if (S.sub === 'reveal' && ((side === 'a' && S.rohanPick === i) || (side === 'r' && S.aanyaPick === i))) { cls += ' theirs'; }
        var myTurn = (side === 'r' && S.rohanPick === null) || (side === 'a' && S.rohanPick !== null && S.aanyaPick === null);
        return '<button type="button" data-pick="' + i + '" data-side="' + side + '" class="' + cls + tap(myTurn && i === 0) + '"' + (myTurn ? '' : ' disabled') + '>' + esc(o) + '</button>';
      }).join('');
      var result = '';
      if (S.sub === 'reveal') {
        result = '<p class="st-reveal"><b>' + esc(f.title) + '</b>' + esc(S.rohanPick === S.aanyaPick ? f.match.replace('{pick}', f.options[S.rohanPick]) : f.differ.replace('{his}', f.options[S.rohanPick]).replace('{hers}', f.options[S.aanyaPick])) + '</p>';
      } else if ((side === 'a' && S.rohanPick === null) || (side === 'r' && S.rohanPick !== null)) {
        result = '<p class="st-wait"><i></i>' + esc(side === 'a' ? f.waiting : D.first.game.their_move.replace('Rohan', 'Aanya')) + '</p>';
      }
      body = '<section class="st-card big"><h3>' + esc(f.question) + '</h3><div class="st-opts">' + opts + '</div>' + result + '</section>';
    } else if (k === 'game') {
      var myTurnG = (side === 'r' && S.turn === 'r') || (side === 'a' && S.turn === 'a');
      var cells = S.jar.map(function (c, i) {
        var free = !c && myTurnG;
        return '<button type="button" data-cell="' + i + '" data-side="' + side + '" class="' + (c || '') + tap(free && i === 0) + '"' + (free ? '' : ' disabled') + '>' + (c ? pix('firefly') : '') + '</button>';
      }).join('');
      var who = S.turn === 'r' ? (side === 'r' ? D.first.game.your_move.replace('Aanya', 'Rohan') : D.first.game.their_move) : (side === 'a' ? D.first.game.your_move : D.first.game.their_move.replace('Rohan', 'Aanya'));
      body = '<section class="st-two"><div class="jar st-jar">' + cells + '</div><div class="st-card"><p class="st-wait on"><i></i>' + esc(who) + '</p></div></section>';
    } else {
      body = '<section class="st-two"><div class="st-card hl"><p>' + esc(f.invite) + '</p></div><div class="st-card">' + lines + '</div></section>';
    }
    return dPage(side, head + body);
  }
  function dDay2(side) {
    var w = D.day2;
    var opts = w.options.map(function (o, i) {
      var cls = S.dayPick === i ? 'mine' : (S.state === 'answered' && i === 1 ? 'theirs' : '');
      return '<button type="button" data-day="' + i + '" class="' + cls + tap(S.state === 'day2open' && i === 0) + '"' + (S.state === 'day2open' ? '' : ' disabled') + '>' + esc(o) + '</button>';
    }).join('');
    var reveal = S.state === 'answered' ? '<p class="st-reveal"><b>Aanya</b>' + esc(w.reveal.replace('{hers}', w.options[1])) + '</p>' : '';
    return dPage(side, '<div class="st-h"><span class="st-eye">' + esc(window.APP.letters.title) + '</span><h2>' + esc(w.letter_title) + '</h2><p>' + esc(w.letter_note) + '</p></div>' +
      '<section class="st-card big"><h3>' + esc(w.question) + '</h3><div class="st-opts">' + opts + '</div>' + reveal + '</section>');
  }
  function dSite(side) {
    var s = S.state;
    if (side === 'a' && s === 'sheet') { return dSheet(); }
    if (side === 'a' && s === 'alone' && S.page === 'play') { return dPlay(); }
    if (side === 'a' && s === 'alone' && S.page === 'watch') { return dWatch(); }
    if (side === 'a' && s === 'alone' && S.page === 'detail') { return dDetail(); }
    if (s === 'first' || s === 'end') { return dTogether(side); }
    if (side === 'r' && (s === 'day2open' || s === 'answered')) { return dDay2('r'); }
    return dHome(side);
  }

  function dkBanner(go, icon, iconCls, title, text) {
    return '<div class="dk-notes"><button type="button" class="dk-banner tap" data-go="' + go + '"><span class="dk-ic ' + iconCls + '">' + icon + '</span>' +
      '<span class="bn-t"><b>' + esc(title) + '</b><span>' + esc(text) + '</span></span><small>' + esc(D.now) + '</small></button></div>';
  }
  function dkChat() {
    var app = S.app, custom = isCustom(), m = custom ? baseMoment() : moment(S.moment), next = custom ? 'join' : 'landing';
    var card = custom ? S.custom.card : m.square, note = custom ? S.custom.message : noteOf(m), hook = custom ? S.custom.gif : (app === 'whatsapp' ? m.hook_gif : m.hook_webp);
    var name = app === 'instagram' ? 'aanya' : 'Aanya';
    var others = [['Kabir', 'See you at 8?', '20:12'], ['Study group', 'Meera: notes are up', 'Yesterday'], ['Mum', 'Call me when you are free', 'Yesterday'], ['Meera', 'haha yes', 'Sunday']];
    var rows = [[name, note, '21:04', true]].concat(others).map(function (r) {
      return '<div class="dk-row' + (r[3] ? ' on' : '') + '"><span class="av">' + esc(r[0].charAt(0).toUpperCase()) + '</span><span class="rt"><b>' + esc(r[0]) + '</b><span>' + esc(r[1]) + '</span></span>' +
        '<small>' + esc(r[2]) + (r[3] ? '<i>1</i>' : '') + '</small></div>';
    }).join('');
    var msgs = '<div class="dk-m text">' + esc(note) + ' <u>' + esc(shortLink(m.links.whatsapp)) + '</u></div>' +
      '<div class="dk-m"><button type="button" class="dk-link" data-go="' + next + '"><img alt="" src="' + esc(card) + '"><span><b>' + esc(custom ? D.sheet.custom_tile : m.heading) + '</b>soultied.app</span></button></div>' +
      picks().map(function (x) { return '<div class="dk-m"><img class="' + (isCard(x.id) ? 'dk-card' : 'dk-stk') + '" alt="' + esc(x.label) + '" src="' + esc(x.clear || x.src) + '"></div>'; }).join('') +
      '<div class="dk-m"><button type="button" class="dk-hook tap stk" data-go="' + next + '" aria-label="' + esc(m.hook) + '"><img alt="" src="' + esc(hook) + '"><em>' + esc(D.desktop.click_to_join) + '</em></button></div>';
    var head = { whatsapp: 'Chats', snapchat: 'Chat', instagram: 'rohan', copy: '' }[app];
    var place = { whatsapp: 'Type a message', snapchat: 'Send a chat', instagram: 'Message...', copy: 'iMessage' }[app];
    var sub = { whatsapp: 'online', snapchat: 'Typing a chat…', instagram: 'Active now', copy: '' }[app];
    var body = '<div class="dk-chat dk-' + app + '"><aside class="dk-list"><div class="dk-lhead"><b>' + esc(head) + '</b></div><div class="dk-search">' + DKI.search + 'Search</div>' + rows + '</aside>' +
      '<section class="dk-conv"><header><span class="av">' + esc(name.charAt(0).toUpperCase()) + '</span><span class="who"><b>' + esc(name) + '</b><small>' + esc(sub) + '</small></span>' +
      '<span class="hi">' + IC.phone + '</span><span class="hi">' + IC.video + '</span></header>' +
      '<div class="dk-msgs"><p class="dk-day">Today 21:04</p><div class="dk-group">' + (app === 'snapchat' ? '<span class="sc-name">AANYA</span>' : '') + '<div class="dk-items">' + msgs + '</div></div></div>' +
      '<footer class="dk-compose"><span class="hi">' + DKI.emoji + '</span><span class="in">' + esc(place) + '</span><span class="hi">' + IC.mic + '</span></footer></section></div>';
    return dkWin('app', PUSH_APP[app], '', body, 'chatwin');
  }
  function dkLanding(joining) {
    var m = moment(S.moment), L = D.landing;
    var body = '<div class="dl"><nav class="dl-nav"><b class="brand">' + pix('hearts') + 'Soultied</b>' + D.desktop.nav_links.map(function (x) { return '<span>' + esc(x) + '</span>'; }).join('') +
      '<span class="site-pill">' + esc(L.free_pill) + '</span></nav><div class="dl-hero"><div class="dl-text"><span class="eyebrow">' + esc(L.eyebrow) + '</span><h2>' + esc(m.heading) + '</h2>' +
      '<p class="lead">' + esc(noteOf(m)) + '</p><ol>' + L.steps.map(function (x, i) { return '<li><b>' + (i + 1) + '</b><span>' + esc(x) + '</span></li>'; }).join('') + '</ol>' +
      '<button type="button" class="go' + tap(!joining) + '" data-go="join">' + esc(m.button) + ' →</button><p class="free">' + esc(L.free) + '</p></div>' +
      '<div class="dl-art"><img alt="" src="' + roomSrc(false) + '"><span class="hero-tag">' + esc(m.label) + '</span></div></div>' +
      (joining ? '<div class="dl-join"><div class="dl-card"><i class="spin"></i><span class="s-chip">' + esc(H.partner) + '</span><p>' + esc(D.joining) + '</p><small>' + esc(D.skipped) + '</small></div></div>' : '') + '</div>';
    return dkWin('safari', '', joining ? 'soultied.app/place' : L.url + '/join', body, 'webwin');
  }
  function deskA(inner) {
    var s = S.state, morning = s.indexOf('day2') === 0 || s === 'answered';
    var url = S.state === 'sheet' ? 'soultied.app/invite' : 'soultied.app/place';
    return dkScreen('a', D.desktop.aanya_label, D.desktop.what.web, dkWin('safari', '', url, dSite('a'), 'webwin'), morning, 'Safari');
  }
  function deskR() {
    var s = S.state, DK = D.desktop, what = DK.what.idle, inner = '', menu = 'Finder', morning = false, run = 'finder';
    if (s === 'sent') {
      inner = dkBanner('chat', appIcon(S.app), S.app, PUSH_APP[S.app] + ' · ' + pushWho(), pushText());
    } else if (s === 'chat') {
      inner = dkChat(); what = DK.what[S.app]; menu = PUSH_APP[S.app]; run = S.app;
    } else if (s === 'landing' || s === 'joining') {
      inner = dkLanding(s === 'joining'); what = DK.what.landing; menu = 'Safari'; run = 'safari';
    } else if (s === 'day2') {
      morning = true; inner = dkBanner('day2open', pix('hearts'), 'soultied', D.day2.push_app, D.day2.push);
    } else if (s !== 'alone' && s !== 'sheet') {
      inner = dkWin('safari', '', 'soultied.app/place', dSite('r'), 'webwin'); what = DK.what.web; menu = 'Safari'; run = 'safari';
      morning = s === 'day2open' || s === 'answered';
    }
    // a window open fills the screen like a full-screen Mac app; the dock shows only on the bare desktop
    var windowed = inner.indexOf('<div class="w ') >= 0;
    return dkScreen('r', DK.rohan_label, what, inner + (windowed ? '' : dkDock('r', run)), morning, menu);
  }
  function deskLayout() {
    var f = S.focus || DK_FOCUS[S.state];
    $('pa').className = 'dk-slot ' + (f === 'a' ? 'big' : f === 'r' ? 'small' : 'half');
    $('pr').className = 'dk-slot ' + (f === 'r' ? 'big' : f === 'a' ? 'small' : 'half');
  }

  // ---------- render ----------
  function renderA() {
    var s = S.state, inner = s === 'sheet' ? sheet() : (s === 'first' || s === 'end') ? together('a') : aanyaHome();
    if (DESK) { $('pa').innerHTML = deskA(inner); return; }
    $('pa').innerHTML = phone(D.aanya_phone, D.aanya_what, inner, { app: true, time: s.indexOf('day2') === 0 || s === 'answered' ? D.lock_time2 : D.lock_time });
  }
  function renderR() {
    if (DESK) { $('pr').innerHTML = deskR(); return; }
    var s = S.state, inner, what = D.rohan_what.lock, opts = {};
    if (s === 'alone' || s === 'sheet') { inner = lock(false); }
    else if (s === 'sent') { inner = lock(false, waPush()); }
    else if (s === 'chat') { inner = chat(); what = S.app === 'whatsapp' ? D.rohan_what.chat : PUSH_APP[S.app] + ' · from Aanya'; }
    else if (s === 'landing') { inner = landing(); what = D.rohan_what.landing; }
    else if (s === 'joining') {
      inner = '<div class="joining"><span class="s-chip">' + esc(H.partner) + '</span><p>' + esc(D.joining) + '</p><small>' + esc(D.skipped) + '</small></div>'; what = D.rohan_what.app;
    }
    else if (s === 'together') { inner = rohanHome(); what = D.rohan_what.app; opts.app = true; }
    else if (s === 'first' || s === 'end') { inner = together('r'); what = D.rohan_what.app; opts.app = true; }
    else if (s === 'day2') {
      inner = lock(true, '<button type="button" class="push tap" data-go="day2open"><span class="ic st">' + pix('hearts') + '</span><span><b>' + esc(D.day2.push_app) + '</b><span>' +
        esc(D.day2.push) + '</span></span><small>' + esc(D.now) + '</small></button>');
      opts.time = D.lock_time2;
    }
    else { inner = day2open('r'); what = D.rohan_what.app; opts.app = true; opts.time = D.lock_time2; }
    $('pr').innerHTML = phone(D.rohan_phone, what, inner, opts);
  }
  function hint() {
    var s = S.state, h = D.hints, k = firstKey();
    var text = h[s] || '';
    if (s === 'alone' && S.page === 'play') { text = G.hint; }
    if (s === 'alone' && S.page === 'watch') { text = W.hint; }
    if (s === 'alone' && S.page === 'detail') { text = SH.hint_detail; }
    if (s === 'sheet' && S.share && curSet()) { text = SH.hint_share; }
    if (s === 'sheet' && isCustom()) { text = h.custom; }
    if (s === 'chat' && isCustom()) { text = h.chat_custom; }
    if (s === 'chat' && S.app === 'snapchat' && !S.snapOpen) { text = h.snap_inbox; }
    if (s === 'first') {
      text = h.first;
      if (k === 'letter' && S.rohanPick !== null && S.aanyaPick === null) { text = h.aanya_turn; }
      if (k === 'game' && S.turn === 'a') { text = h.aanya_turn; }
      if ((k === 'letter' && S.rohanPick === null) || (k === 'game' && S.turn === 'r')) { text = h.together; }
    }
    if (s === 'first' && k === 'movie' && S.sub === 'play') { text = RM['hint_' + roomStage()]; }
    if (s === 'day2open') { text = h.answer; }
    if (s === 'answered') { text = h.done; }
    $('hint').textContent = text;
  }
  function rail() {
    var at = STEP_OF[S.state];
    $('rail').innerHTML = D.steps.map(function (name, i) {
      return '<button type="button" data-step="' + i + '" class="' + (i === at ? 'on' : i < at ? 'done' : '') + '"><b>' + (i < at ? '✓' : i + 1) + '</b>' + esc(name) + '</button>';
    }).join('');
    var wire = document.querySelector('.ac-wire'); if (wire) { wire.classList.toggle('live', at >= 2); }
  }
  function render() { renderA(); renderR(); hint(); rail(); if (DESK) { deskLayout(); } }

  function burst(id, icon) {
    var box = $(id); if (!box) { return; }
    for (var i = 0; i < 7; i++) {
      var sp = document.createElement('span');
      sp.style.left = (30 + Math.random() * 40) + '%'; sp.style.animationDelay = (i * 0.15) + 's'; sp.innerHTML = pix(icon || 'heart');
      box.appendChild(sp);
    }
  }
  function line(side, who, text) {
    var box = $('lines-' + side); if (!box) { return; }
    var p = document.createElement('p'); p.className = 'bubble'; p.innerHTML = '<b>' + esc(who) + '</b>' + esc(text); box.appendChild(p);
  }

  // ---------- moves ----------
  function go(state) {
    S.state = state; S.focus = null; render();
    if (state === 'joining') { setTimeout(function () { if (S.state === 'joining') { go('together'); burst('burst-a'); burst('burst-r'); } }, 1900); }
  }
  function startFirst() {
    var k = firstKey();
    S.state = 'first'; S.focus = null;
    if (k === 'movie') {
      S.sub = 'count'; S.count = 3; render();
      var t = setInterval(function () {
        S.count -= 1;
        if (S.count > 0) { render(); return; }
        clearInterval(t); S.sub = 'play'; render();
        var vids = document.querySelectorAll('.watch2 video');
        vids.forEach(function (v) { v.currentTime = 0; v.play().catch(function () {}); });
        syncRoom();
      }, 800);
      return;
    }
    S.sub = 'ask'; render();
    if (k === 'seat' || k === 'night') {
      setTimeout(function () {
        burst('burst-a', k === 'night' ? 'star' : 'heart');
        line('a', 'Rohan', F().line); line('r', 'Rohan', F().line);
        setTimeout(function () { if (S.state === 'first') { S.state = 'end'; render(); } }, 2200);
      }, 300);
    }
  }

  // Pick a moment or a game. Moving between the custom moment and the custom game swaps the ideas in the maker.
  function pickMoment(key) {
    var was = S.moment;
    if (key === 'custom-game' && was !== 'custom-game') { S.prompt = G.chips[0]; S.custom = null; }
    if (key === 'custom-watch' && was !== 'custom-watch') { S.prompt = W.chips[0]; S.custom = null; }
    if (key === 'custom' && was !== 'custom') { S.prompt = (window.STUDIO && STUDIO.chips[0]) || ''; S.custom = null; }
    if (key !== was) { S.msg = 0; S.copied = false; }
    if (SETS[key] && key !== was) { S.libTab = null; S.extras = [SETS[key].stickers[0].id]; }
    else if (kindOf(key) !== kindOf(was)) { S.libTab = null; S.extras = isGame(key) ? ['gs-gameon'] : isWatch(key) ? ['ws-popcorn'] : ['fm-love']; }
    S.moment = key;
    if (isGame(key)) { S.lastGame = key; } else if (isWatch(key)) { S.lastWatch = key; } else { S.lastMoment = key; }
  }
  // Make your own sticker for the picked game: its picture, a face that matches your words, your words as the caption.
  var SETW = D.sets;
  function feelingOf(text) {
    var t = ' ' + text.toLowerCase() + ' ', found = 'tease';
    ['sorry', 'miss', 'love', 'win'].some(function (f) {
      return (SETW.feel_words[f] || []).some(function (w) { if (t.indexOf(w) >= 0) { found = f; return true; } return false; });
    });
    return found;
  }
  function ownMaker() {
    var st = curSet(); if (!st) { return ''; }
    var name = moment(S.moment).label;
    return '<div class="own"><span class="spark">✦</span><input id="own-text" maxlength="28" autocomplete="off" placeholder="' + esc(SETW.maker_placeholder) + '" value="' + esc(S.ownText || '') + '">' +
      '<button type="button" data-go="own">' + esc(SETW.maker_button) + '</button><small>' + esc(SETW.maker_note.replace('{name}', name)) + '</small></div>';
  }
  function loadImg(src) { return new Promise(function (ok) { var i = new Image(); i.onload = function () { ok(i); }; i.src = src; }); }
  function scrollTopA() { var v = $('pa').querySelector('.sview, .site'); if (v) { v.scrollTop = 0; } }
  // stickers and cards picked on the share screen: mark them in place, and refresh the preview row
  function syncPicks() {
    $('pa').querySelectorAll('[data-extra]').forEach(function (b) { b.classList.toggle('on', S.extras.indexOf(b.getAttribute('data-extra')) >= 0); });
    var m = moment(S.moment);
    $('pa').querySelectorAll('.st-pextras').forEach(function (row) {
      row.innerHTML = picks().map(function (x) { return '<img alt="" src="' + esc(x.clear || x.src) + '">'; }).join('') + '<img alt="" src="' + esc(m.hook_gif) + '">';
    });
  }

  // ---------- face stickers from one couple photo: cut both faces, make a moving pack. All on this device. ----------
  var FP = D.sheet.faces, PAL = { ink: '#2B1E1C', paper: '#FFF8EA', terracotta: '#B8674F', sage: '#8A9A72', butter: '#E2B359', cocoa: '#7A5A48', starlight: '#1B1F3A' };
  var FBADGE = { love: 'terracotta', tease: 'cocoa', win: 'sage', sorry: 'cocoa', miss: 'starlight' };
  var FPLATE = { us: 'cocoa', boop: 'sage', cutie: 'starlight', winner: 'butter', sorry: 'cocoa', miss: 'starlight', mwah: 'terracotta', movie: 'starlight' };
  // one photo of the two of you: it makes the invite sticker, the face stickers and the wall art
  function couplePhoto(desk) {
    var f = S.faces, sh = D.sheet;
    var stage = f ? '<div class="fp-stage"><img alt="" src="' + esc(f.src) + '" draggable="false">' + f.pts.map(function (p, i) {
      return '<span class="fp-ring r' + i + '" data-face="' + i + '" style="left:' + (p.x * 100) + '%;top:' + (p.y * 100) + '%;width:' + (p.r * 200) + '%"><em>' + esc(i ? sh.photo_them : sh.photo_you) + '</em><i data-grow="1"></i></span>';
    }).join('') + '</div><p class="fp-hint">' + esc(FP.hint) + '</p>' : '<label class="fp-drop"><span>＋</span><b>' + esc(FP.add) + '</b><input type="file" accept="image/*" data-couple="1" hidden></label>';
    return '<div class="fp one' + (desk ? ' desk' : '') + '"><span class="' + (desk ? 'st-label' : 'mlabel') + '">' + esc(sh.photos_label) + '</span>' + stage +
      '<div class="fp-row">' + (f ? '<label class="fp-chip">' + esc(FP.change) + '<input type="file" accept="image/*" data-couple="1" hidden></label>' : '') +
      '<button type="button" class="fp-chip" data-go="couplesample">' + esc(FP.sample) + '</button></div></div>';
  }
  function faceBlock(desk) {
    var f = S.faces, sh = D.sheet, btn = desk ? 'st-btn wide' : 's-btn';
    var stage = f ? '<div class="fp-stage"><img alt="" src="' + esc(f.src) + '" draggable="false">' + f.pts.map(function (p, i) {
      return '<span class="fp-ring r' + i + '" data-face="' + i + '" style="left:' + (p.x * 100) + '%;top:' + (p.y * 100) + '%;width:' + (p.r * 200) + '%"><em>' + esc(i ? sh.photo_them : sh.photo_you) + '</em><i data-grow="1"></i></span>';
    }).join('') + '</div><p class="fp-hint">' + esc(FP.hint) + '</p>' : '<label class="fp-drop"><span>＋</span><b>' + esc(FP.add) + '</b><input type="file" accept="image/*" data-couple="1" hidden></label>';
    var pack = S.pack.length ? '<h5 class="fp-h">' + esc(FP.title) + '</h5><p class="fp-hint">' + esc(FP.pick) + '</p><div class="fp-pack">' + S.pack.map(function (p) {
      return '<button type="button" data-packpick="' + p.id + '" class="' + (S.packPick.indexOf(p.id) >= 0 ? 'on' : '') + '"><img alt="' + esc(p.label) + '" src="' + p.src + '"></button>';
    }).join('') + '</div>' : '';
    if (!f) { return ''; }
    return '<div class="fp' + (desk ? ' desk' : '') + '"><span class="fp-label">' + esc(FP.label) + '</span>' +
      (f ? '<button type="button" class="' + btn + tap(!S.pack.length && !S.packing) + '" data-go="facepack" style="width:100%">' + esc(S.packing ? FP.making : FP.make) + ' ✦</button>' : '') + pack + artBlock(desk) + '</div>';
  }
  function renderKeep() {
    var v = $('pa').querySelector('.sview, .site'), top = v ? v.scrollTop : 0;
    renderA(); v = $('pa').querySelector('.sview, .site'); if (v) { v.scrollTop = top; }
  }
  function loadCouple(src, pts) {
    var img = new Image();
    img.onload = function () {
      var guess = pts || [{ x: 0.34, y: 0.42, r: 0.13 }, { x: 0.66, y: 0.42, r: 0.13 }];
      S.faces = { img: img, src: src, pts: guess.map(function (p) { return { x: p.x, y: p.y, r: p.r }; }) };
      S.pack = []; S.packPick = []; S.art = null; S.artStyle = null; renderKeep();
      if (!pts && window.FaceDetector) {                      // where the browser can find faces, put the circles on them
        try {
          new window.FaceDetector({ maxDetectedFaces: 2 }).detect(img).then(function (found) {
            if (found.length < 2) { return; }
            found.sort(function (a, b) { return a.boundingBox.x - b.boundingBox.x; });
            S.faces.pts = found.slice(0, 2).map(function (d) { var b = d.boundingBox; return { x: (b.x + b.width / 2) / img.width, y: (b.y + b.height / 2) / img.height, r: b.width * 0.62 / img.width }; });
            renderKeep();
          }).catch(function () {});
        } catch (err) { /* no face finder here: the circles stay where they are */ }
      }
    };
    img.src = src;
  }
  var fdrag = null;
  document.addEventListener('pointerdown', function (e) {
    var ring = e.target.closest && e.target.closest('.fp-ring'); if (!ring || !S.faces) { return; }
    fdrag = { i: +ring.getAttribute('data-face'), grow: !!e.target.closest('[data-grow]'), stage: ring.parentNode, ring: ring };
    e.preventDefault();
  });
  document.addEventListener('pointermove', function (e) {
    if (!fdrag) { return; }
    var b = fdrag.stage.getBoundingClientRect(), p = S.faces.pts[fdrag.i];
    var x = (e.clientX - b.left) / b.width, y = (e.clientY - b.top) / b.height;
    if (fdrag.grow) { var dx = x - p.x, dy = (y - p.y) * b.height / b.width; p.r = Math.max(0.04, Math.min(0.4, Math.sqrt(dx * dx + dy * dy) / 1.414)); }
    else { p.x = Math.max(0, Math.min(1, x)); p.y = Math.max(0, Math.min(1, y)); }
    fdrag.ring.style.left = (p.x * 100) + '%'; fdrag.ring.style.top = (p.y * 100) + '%'; fdrag.ring.style.width = (p.r * 200) + '%';
  });
  document.addEventListener('pointerup', function () { fdrag = null; });

  function faceCut(i, px) {
    var f = S.faces, p = f.pts[i], W = f.img.naturalWidth, H = f.img.naturalHeight, r = p.r * W;
    var c = document.createElement('canvas'); c.width = c.height = px;
    var x = c.getContext('2d'); x.beginPath(); x.arc(px / 2, px / 2, px / 2, 0, 6.2832); x.clip();
    x.drawImage(f.img, p.x * W - r, p.y * H - r, 2 * r, 2 * r, 0, 0, px, px);
    return c;
  }
  function rr(x, X, Y, w, h, r) { x.beginPath(); x.moveTo(X + r, Y); x.arcTo(X + w, Y, X + w, Y + h, r); x.arcTo(X + w, Y + h, X, Y + h, r); x.arcTo(X, Y + h, X, Y, r); x.arcTo(X, Y, X + w, Y, r); x.closePath(); }
  function shade(hex, k) {                                   // k > 0 lighter, k < 0 darker
    var n = parseInt(hex.slice(1), 16), c = [n >> 16, (n >> 8) & 255, n & 255].map(function (v) { return Math.round(k > 0 ? v + (255 - v) * k : v * (1 + k)); });
    return 'rgb(' + c.join(',') + ')';
  }
  function plate(x, tint) {
    rr(x, 26, 40, 460, 362, 58); x.fillStyle = PAL.ink; x.fill();
    rr(x, 32, 46, 448, 350, 52); x.fillStyle = shade(tint, -0.2); x.fill();
    rr(x, 32, 46, 448, 334, 52); x.fillStyle = tint; x.fill();
    rr(x, 50, 62, 412, 290, 40); x.fillStyle = shade(tint, 0.08); x.fill();
    rr(x, 74, 80, 364, 236, 30); x.fillStyle = shade(tint, 0.14); x.fill();
    x.fillStyle = shade(tint, 0.45); x.fillRect(96, 52, 320, 6);
    x.fillStyle = shade(tint, 0.6); [[64, 84], [440, 96], [70, 340], [436, 330]].forEach(function (s) { x.fillRect(s[0] - 6, s[1] - 1, 13, 3); x.fillRect(s[0] - 1, s[1] - 6, 3, 13); });
  }
  function head(x, cut, cx, cy, rad, o) {
    o = o || {};
    x.save(); x.translate(cx, cy); x.rotate(o.rot || 0); x.scale(o.sx || 1, o.sy || 1);
    x.fillStyle = 'rgba(43,30,28,.28)'; x.beginPath(); x.arc(7, 10, rad + 10, 0, 6.2832); x.fill();
    x.fillStyle = PAL.ink; x.beginPath(); x.arc(0, 0, rad + 10, 0, 6.2832); x.fill();
    x.fillStyle = '#fff'; x.beginPath(); x.arc(0, 0, rad + 6, 0, 6.2832); x.fill();
    x.drawImage(cut, -rad, -rad, rad * 2, rad * 2);
    x.fillStyle = 'rgba(240,120,120,.35)'; [-1, 1].forEach(function (s) { x.beginPath(); x.ellipse(s * rad * 0.5, rad * 0.38, rad * 0.2, rad * 0.11, 0, 0, 6.2832); x.fill(); });
    x.fillStyle = 'rgba(255,255,255,.55)'; x.beginPath(); x.ellipse(-rad * 0.45, -rad * 0.62, rad * 0.18, rad * 0.09, -0.6, 0, 6.2832); x.fill();
    x.restore();
  }
  function body(x, cx, top, rad, col) {
    var w = rad * 1.25, h = rad * 0.8;
    rr(x, cx - w / 2 - 5, top - 5, w + 10, h + 10, rad * 0.4); x.fillStyle = PAL.ink; x.fill();
    rr(x, cx - w / 2, top, w, h, rad * 0.36); x.fillStyle = col; x.fill();
    x.fillStyle = shade(col, 0.25); x.fillRect(cx - w / 2 + rad * 0.2, top + 6, w - rad * 0.4, 5);
  }
  var HEART = [' XX XX ', 'XXXXXXX', 'XXXXXXX', ' XXXXX ', '  XXX  ', '   X   '];
  function pixels(x, rows, px, py, k, col, line) {
    rows.forEach(function (r, j) { for (var i = 0; i < r.length; i++) { if (r[i] === 'X') { x.fillStyle = line || PAL.ink; x.fillRect(px + i * k - 2, py + j * k - 2, k + 4, k + 4); } } });
    rows.forEach(function (r, j) { for (var i = 0; i < r.length; i++) { if (r[i] === 'X') { x.fillStyle = col; x.fillRect(px + i * k, py + j * k, k, k); } } });
  }
  function heart(x, cx, cy, k, col) { pixels(x, HEART, cx - 3.5 * k, cy - 3 * k, k, col || '#E0605A'); x.fillStyle = 'rgba(255,255,255,.7)'; x.fillRect(cx - 2.5 * k, cy - 2 * k, k, k); }
  function spark(x, cx, cy, k, col) { x.fillStyle = col || PAL.paper; x.fillRect(cx - k * 2, cy - k / 2, k * 4, k); x.fillRect(cx - k / 2, cy - k * 2, k, k * 4); }
  function crown(x, cx, cy, k) { pixels(x, ['X  X  X', 'XX XX X'.replace(/ /g, 'X').slice(0, 7), 'XXXXXXX', 'XXXXXXX'], cx - 3.5 * k, cy - 2 * k, k, PAL.butter); x.fillStyle = '#E0605A'; x.fillRect(cx - k / 2, cy, k, k); }
  function cloud(x, cx, cy, k) { pixels(x, ['  XXX   ', ' XXXXXX ', 'XXXXXXXX', 'XXXXXXXX'], cx - 4 * k, cy - 2 * k, k, '#DCE3F0'); }
  function drop(x, cx, cy, k, col) { pixels(x, [' X ', 'XXX', 'XXX', ' X '], cx - 1.5 * k, cy, k, col || '#9CC6EA'); }
  var ANIM = {
    us: function (x, ph, A, B) {
      var a = Math.sin(ph) * 9, b = Math.sin(ph + Math.PI) * 9;
      body(x, 178, 268 + a, 78, PAL.sage); body(x, 334, 268 + b, 78, PAL.terracotta);
      head(x, A, 178, 196 + a, 76, { rot: -0.08 }); head(x, B, 334, 196 + b, 76, { rot: 0.08 });
      for (var i = 0; i < 3; i++) { var t = ((ph / 6.2832) + i / 3) % 1; heart(x, 256 + Math.sin(t * 9) * 14, 300 - t * 230, 6 - i, '#E0605A'); }
    },
    boop: function (x, ph, A, B) {
      var push = Math.max(0, Math.sin(ph)), gap = 60 * (1 - push), sq = push > 0.92 ? 0.06 : 0;
      head(x, A, 256 - 86 - gap, 214, 82, { rot: 0.12 * push, sx: 1 - sq, sy: 1 + sq }); head(x, B, 256 + 86 + gap, 214, 82, { rot: -0.12 * push, sx: 1 - sq, sy: 1 + sq });
      if (push > 0.85) { spark(x, 256, 112, 7, PAL.butter); spark(x, 222, 92, 4); spark(x, 292, 96, 4); }
    },
    cutie: function (x, ph, A, B) {
      var s = Math.sin(ph * 2) * 0.05;
      for (var i = 0; i < 4; i++) { var t = ph + i * Math.PI / 2, hx = 256 + Math.cos(t) * 168, hy = 216 + Math.sin(t) * 112; if (Math.sin(t) < 0) { heart(x, hx, hy, 6, '#E0605A'); } }
      head(x, B, 256, 216, 118, { sx: 1 + s, sy: 1 - s });
      for (var j = 0; j < 4; j++) { var u = ph + j * Math.PI / 2; if (Math.sin(u) >= 0) { heart(x, 256 + Math.cos(u) * 168, 216 + Math.sin(u) * 112, 7, '#E0605A'); } }
    },
    winner: function (x, ph, A) {
      var up = -Math.abs(Math.sin(ph)) * 22;
      for (var i = 0; i < 18; i++) { var cx = 60 + (i * 97) % 392, cy = 60 + ((i * 53 + ph / 6.2832 * 340) % 330); x.fillStyle = [PAL.terracotta, PAL.sage, PAL.paper, PAL.starlight][i % 4]; x.fillRect(cx, cy, 10, 10); }
      body(x, 256, 300 + up, 96, PAL.terracotta); head(x, A, 256, 222 + up, 98); crown(x, 256, 100 + up, 12);
    },
    sorry: function (x, ph, A) {
      var r = Math.sin(ph) * 0.16;
      body(x, 256, 296, 96, PAL.sage); head(x, A, 256, 214, 100, { rot: r });
      x.fillStyle = PAL.ink; [-1, 1].forEach(function (s) { x.beginPath(); x.arc(256 + s * 34, 314, 22, 0, 6.2832); x.fill(); });
      x.fillStyle = '#E8B48C'; [-1, 1].forEach(function (s) { x.beginPath(); x.arc(256 + s * 34, 314, 17, 0, 6.2832); x.fill(); });
      drop(x, 372, 104 + Math.abs(Math.sin(ph)) * 10, 8);
    },
    miss: function (x, ph, A, B) {
      body(x, 156, 280, 74, PAL.sage); head(x, A, 156, 210, 74, { rot: -0.1 });
      body(x, 356, 280, 74, PAL.terracotta); head(x, B, 356, 210 + Math.sin(ph) * 6, 74, { rot: 0.1 + Math.sin(ph) * 0.06 });
      cloud(x, 156, 96, 10); for (var i = 0; i < 3; i++) { drop(x, 126 + i * 30, 120 + ((ph / 6.2832 * 60 + i * 20) % 50), 5); }
      var p = 1 + Math.sin(ph * 2) * 0.15; x.save(); x.translate(256, 214); x.scale(p, p); heart(x, 0, 0, 5, '#E0605A'); x.restore();
    },
    mwah: function (x, ph, A) {
      var lean = Math.max(0, Math.sin(ph));
      body(x, 216, 300, 96, PAL.sage); head(x, A, 216 + lean * 14, 216, 98, { rot: 0.18 * lean });
      for (var i = 0; i < 3; i++) { var t = ((ph / 6.2832) + i / 3) % 1; heart(x, 330 + t * 120, 200 - t * 100 + Math.sin(t * 12) * 8, 4 + i, '#E0605A'); }
      pixels(x, ['XX XX', 'XXXXX', ' XXX '], 316, 236, 8, '#D9485A');
    },
    movie: function (x, ph, A, B) {
      head(x, A, 176, 196 + Math.sin(ph) * 5, 74, { rot: -0.1 }); head(x, B, 336, 196 + Math.sin(ph + 2) * 5, 74, { rot: 0.1 });
      rr(x, 196, 236, 120, 140, 10); x.fillStyle = PAL.ink; x.fill();
      x.fillStyle = PAL.paper; x.fillRect(202, 242, 108, 128); x.fillStyle = PAL.terracotta; for (var k = 0; k < 4; k++) { x.fillRect(208 + k * 27, 242, 13, 128); }
      for (var i = 0; i < 7; i++) { var t = ((ph / 6.2832) * 2 + i / 7) % 1, px = 214 + (i * 37) % 90, py = 232 - Math.sin(t * Math.PI) * 70; x.fillStyle = PAL.ink; x.fillRect(px - 2, py - 2, 18, 18); x.fillStyle = '#FFF4D6'; x.fillRect(px, py, 14, 14); }
    }
  };
  function badge(x, text, colName) {
    var size = 46; x.font = '700 ' + size + 'px "Pixelify Sans"';
    while (x.measureText(text).width > 380) { size -= 3; x.font = '700 ' + size + 'px "Pixelify Sans"'; }
    var w = x.measureText(text).width + 56, X = 256 - w / 2, Y = 404, col = PAL[colName];
    x.fillStyle = PAL.ink; x.fillRect(X + 6, Y + 8, w, 62); x.fillRect(X - 4, Y - 4, w + 8, 70);
    x.fillStyle = col; x.fillRect(X, Y, w, 62); x.fillStyle = shade(col, 0.32); x.fillRect(X, Y, w, 6); x.fillStyle = shade(col, -0.28); x.fillRect(X, Y + 56, w, 6);
    x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillStyle = PAL.ink; x.fillText(text, 259, Y + 35); x.fillStyle = PAL.paper; x.fillText(text, 256, Y + 32);
  }
  function dieCut(art) {
    var W = art.width, sil = document.createElement('canvas'); sil.width = sil.height = W;
    var y = sil.getContext('2d'); y.drawImage(art, 0, 0); y.globalCompositeOperation = 'source-in'; y.fillStyle = '#fff'; y.fillRect(0, 0, W, W);
    var edge = document.createElement('canvas'); edge.width = edge.height = W;
    var e = edge.getContext('2d'); for (var a = 0; a < 32; a++) { [14, 9, 4].forEach(function (r) { e.drawImage(sil, Math.cos(a / 32 * 6.283) * r, Math.sin(a / 32 * 6.283) * r); }); }
    var out = document.createElement('canvas'); out.width = out.height = W;
    var z = out.getContext('2d');
    z.save(); z.filter = 'blur(9px)'; z.globalAlpha = 0.32; z.drawImage(edge, 0, 8); z.restore();
    z.save(); z.globalCompositeOperation = 'source-over'; z.drawImage(edge, 0, 0); z.restore();
    z.drawImage(art, 0, 0);
    return out;
  }
  function stickerFrame(t, ph, A, B, label) {
    var c = document.createElement('canvas'); c.width = c.height = 512;
    var x = c.getContext('2d'); x.imageSmoothingEnabled = true;
    var art = document.createElement('canvas'); art.width = art.height = 512;
    var a = art.getContext('2d');
    plate(a, PAL[FPLATE[t.key]]);
    a.save(); rr(a, 0, 0, 512, 398, 0); a.clip(); a.restore();
    ANIM[t.key](a, ph, A, B);
    badge(a, label, FBADGE[t.feel] === FPLATE[t.key] ? 'terracotta' : FBADGE[t.feel]);
    x.drawImage(dieCut(art), 0, 0);
    return c;
  }
  // a moving PNG (APNG): clear edges like a WhatsApp sticker, and it plays in any browser
  var CRCT = (function () { var t = []; for (var n = 0; n < 256; n++) { var c = n; for (var k = 0; k < 8; k++) { c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; } t[n] = c >>> 0; } return t; })();
  function crc(b) { var c = 0xFFFFFFFF; for (var i = 0; i < b.length; i++) { c = CRCT[(c ^ b[i]) & 255] ^ (c >>> 8); } return (c ^ 0xFFFFFFFF) >>> 0; }
  function chunk(type, data) {
    var out = new Uint8Array(12 + data.length), dv = new DataView(out.buffer);
    dv.setUint32(0, data.length); for (var i = 0; i < 4; i++) { out[4 + i] = type.charCodeAt(i); }
    out.set(data, 8); dv.setUint32(8 + data.length, crc(out.subarray(4, 8 + data.length))); return out;
  }
  function chunks(buf) {
    var b = new Uint8Array(buf), dv = new DataView(buf), at = 8, list = [];
    while (at < b.length) { var len = dv.getUint32(at); list.push({ type: String.fromCharCode(b[at + 4], b[at + 5], b[at + 6], b[at + 7]), data: b.subarray(at + 8, at + 8 + len) }); at += 12 + len; }
    return list;
  }
  function apng(frames, ms) {
    return Promise.all(frames.map(function (c) { return new Promise(function (ok) { c.toBlob(function (bl) { bl.arrayBuffer().then(ok); }, 'image/png'); }); })).then(function (bufs) {
      var parts = [new Uint8Array([137, 80, 78, 71, 13, 10, 26, 10])], seq = 0, W = frames[0].width, H = frames[0].height;
      var head0 = chunks(bufs[0]).filter(function (c) { return c.type === 'IHDR'; })[0];
      parts.push(chunk('IHDR', head0.data));
      var ac = new Uint8Array(8); new DataView(ac.buffer).setUint32(0, bufs.length); parts.push(chunk('acTL', ac));
      bufs.forEach(function (buf, i) {
        var fc = new Uint8Array(26), dv = new DataView(fc.buffer);
        dv.setUint32(0, seq++); dv.setUint32(4, W); dv.setUint32(8, H); dv.setUint16(20, ms); dv.setUint16(22, 1000); fc[24] = 1; fc[25] = 0;
        parts.push(chunk('fcTL', fc));
        chunks(buf).filter(function (c) { return c.type === 'IDAT'; }).forEach(function (c) {
          if (i === 0) { parts.push(chunk('IDAT', c.data)); return; }
          var d = new Uint8Array(4 + c.data.length); new DataView(d.buffer).setUint32(0, seq++); d.set(c.data, 4); parts.push(chunk('fdAT', d));
        });
      });
      parts.push(chunk('IEND', new Uint8Array(0)));
      return URL.createObjectURL(new Blob(parts, { type: 'image/png' }));
    });
  }
  function makePack() {
    if (!S.faces || S.packing) { return; }
    S.packing = true; renderKeep();
    var N = 10;
    document.fonts.load('700 46px "Pixelify Sans"').then(function () {
      var A = faceCut(0, 240), B = faceCut(1, 240), stamp = Date.now().toString(36);
      return Promise.all(FP.pack.map(function (t) {
        var frames = []; for (var f = 0; f < N; f++) { frames.push(stickerFrame(t, f / N * 6.2832, A, B, t.caption)); }
        return apng(frames, 90).then(function (url) { return { id: 'face-' + t.key + '-' + stamp, label: t.caption, src: url, clear: url, feeling: t.feel }; });
      }));
    }).then(function (pack) {
      S.pack = pack; S.packPick = pack.slice(0, 2).map(function (p) { return p.id; }); S.packing = false;
      if (!S.custom || S.custom.fromFaces) { S.custom = { gif: pack[0].src, card: pack[0].src, message: D.sheet.custom_message, fromFaces: true }; }   // the face pack alone is enough to send
      renderKeep();
    });
  }

  // ---------- the couple photo as art: three looks, hung on the room's wall, or sent as a sticker ----------
  function roomSrc(t) { return (S.walls && S.walls[t ? 'together' : 'alone']) || 'generated/app_room_' + (t ? 'together' : 'alone') + '.png'; }
  function artCrop() {                                       // the part of the photo around both faces, 4:5
    var f = S.faces, W = f.img.naturalWidth, H = f.img.naturalHeight;
    var cx = (f.pts[0].x + f.pts[1].x) / 2 * W, cy = (f.pts[0].y + f.pts[1].y) / 2 * H;
    var span = Math.abs(f.pts[0].x - f.pts[1].x) * W + (f.pts[0].r + f.pts[1].r) * W * 1.6;
    var w = Math.min(W, span), h = Math.min(H, w * 1.25); w = h / 1.25;
    var x = Math.max(0, Math.min(W - w, cx - w / 2)), y = Math.max(0, Math.min(H - h, cy - h * 0.42));
    return [x, y, w, h];
  }
  function px(c) { return c.getContext('2d').getImageData(0, 0, c.width, c.height); }
  function makeArt(style) {
    var r = artCrop(), W = 400, H = 500, c = document.createElement('canvas'); c.width = W; c.height = H;
    var x = c.getContext('2d');
    if (style === 'pixel') {                                  // small, posterised, then blown up with hard pixels
      var s = document.createElement('canvas'); s.width = 64; s.height = 80;
      var y = s.getContext('2d'); y.drawImage(S.faces.img, r[0], r[1], r[2], r[3], 0, 0, 64, 80);
      var d = px(s); for (var i = 0; i < d.data.length; i += 4) { for (var k = 0; k < 3; k++) { d.data[i + k] = Math.round(d.data[i + k] / 42) * 42 + 8; } }
      y.putImageData(d, 0, 0); x.imageSmoothingEnabled = false; x.drawImage(s, 0, 0, W, H);
    } else {
      x.drawImage(S.faces.img, r[0], r[1], r[2], r[3], 0, 0, W, H);
      var src = px(c), g = new Float32Array(W * H);
      for (var j = 0; j < W * H; j++) { g[j] = 0.3 * src.data[j * 4] + 0.59 * src.data[j * 4 + 1] + 0.11 * src.data[j * 4 + 2]; }
      var out = x.createImageData(W, H);
      if (style === 'sketch') {                               // pencil: colour-dodge the grey picture with its blurred negative, on warm paper
        var b = document.createElement('canvas'); b.width = W; b.height = H; var bx = b.getContext('2d');
        bx.filter = 'invert(1) grayscale(1) blur(5px)'; bx.drawImage(c, 0, 0); var bl = px(b);
        for (var q = 0; q < W * H; q++) {
          var v = Math.min(255, g[q] * 255 / Math.max(1, 255 - bl.data[q * 4])), t = Math.pow(v / 255, 3);   // pencil strength
          var grain = 0.94 + 0.06 * (((q * 2654435761) >>> 0) % 1000) / 1000;                             // paper tooth, seeded
          var paper = [250, 240, 222];
          for (var cc = 0; cc < 3; cc++) { var tint = paper[cc] * 0.5 + src.data[q * 4 + cc] * 0.5; out.data[q * 4 + cc] = Math.min(255, tint * t * grain); }
          out.data[q * 4 + 3] = 255;
        }
      } else {                                                // cartoon: flat colour bands with ink lines on the edges
        for (var e = 0; e < W * H; e++) {
          var xx = e % W, yy = (e / W) | 0, edge = 0;
          if (xx > 0 && yy > 0 && xx < W - 1 && yy < H - 1) { var gx = g[e + 1] - g[e - 1], gy = g[e + W] - g[e - W]; edge = Math.sqrt(gx * gx + gy * gy); }
          var lum = Math.max(1, g[e]), band = (Math.floor(lum / 48) + 0.6) * 48, k2 = band / lum;     // flat light bands, true colours
          for (var ch = 0; ch < 3; ch++) { out.data[e * 4 + ch] = edge > 34 ? 43 : Math.min(255, src.data[e * 4 + ch] * k2 * 1.04); }
          out.data[e * 4 + 3] = 255;
        }
      }
      x.putImageData(out, 0, 0);
    }
    return c;
  }
  function framed(art, w) {                                  // a wooden frame with a cream mount
    var h = Math.round(w * 1.25), c = document.createElement('canvas'); c.width = w; c.height = h;
    var x = c.getContext('2d'), f = Math.round(w * 0.07), m = Math.round(w * 0.06);
    x.fillStyle = PAL.ink; x.fillRect(0, 0, w, h); x.fillStyle = '#7A5A48'; x.fillRect(2, 2, w - 4, h - 4);
    x.fillStyle = '#9b7458'; x.fillRect(2, 2, w - 4, 3); x.fillStyle = PAL.paper; x.fillRect(f, f, w - 2 * f, h - 2 * f);
    x.imageSmoothingEnabled = false; x.drawImage(art, f + m, f + m, w - 2 * (f + m), h - 2 * (f + m));
    return c;
  }
  function hangArt() {
    if (!S.art) { return; }
    var art = S.art.canvas;
    Promise.all([loadImg('generated/app_room_together.png'), loadImg('generated/app_room_alone.png')]).then(function (rooms) {
      S.walls = {};
      ['together', 'alone'].forEach(function (k, i) {
        var room = rooms[i], c = document.createElement('canvas'); c.width = room.width; c.height = room.height;
        var x = c.getContext('2d'); x.imageSmoothingEnabled = false; x.drawImage(room, 0, 0);
        x.fillStyle = '#3d3240'; x.fillRect(44, 130, 130, 100);              // take down the old heart picture
        var fr = framed(art, 132); x.fillStyle = 'rgba(0,0,0,.3)'; x.fillRect(46, 112, 132, 165); x.drawImage(fr, 40, 104);
        S.walls[k] = c.toDataURL('image/png');
      });
      S.hangAnim = true; renderKeep(); setTimeout(function () { S.hangAnim = false; }, 1200);
    });
  }
  function artSticker() {
    if (!S.art) { return; }
    var N = 10, frames = [], art = S.art.canvas;
    document.fonts.load('700 46px "Pixelify Sans"').then(function () {
      for (var f = 0; f < N; f++) {
        var ph = f / N * 6.2832, a = document.createElement('canvas'); a.width = a.height = 512;
        var x = a.getContext('2d');
        x.save(); x.translate(256, 214); x.rotate(Math.sin(ph) * 0.07);           // a little polaroid that wobbles
        x.fillStyle = 'rgba(43,30,28,.25)'; x.fillRect(-142, -168, 296, 350);
        x.fillStyle = PAL.ink; x.fillRect(-152, -180, 304, 356); x.fillStyle = PAL.paper; x.fillRect(-146, -174, 292, 344);
        x.drawImage(art, -128, -156, 256, 280);
        x.restore();
        heart(x, 420, 90 + Math.sin(ph) * 8, 6, '#E0605A'); heart(x, 92, 120 + Math.cos(ph) * 8, 4, '#E0605A'); spark(x, 410, 300, 5, PAL.butter);
        badge(x, FP.art_caption, 'terracotta');
        frames.push(dieCut(a));
      }
      return apng(frames, 100);
    }).then(function (url) {
      var item = { id: 'art-' + S.artStyle + '-' + Date.now().toString(36), label: FP.art_caption, src: url, clear: url, feeling: 'love' };
      S.pack = [item].concat(S.pack); S.packPick = [item.id].concat(S.packPick).slice(0, 3);
      if (!S.custom || S.custom.fromFaces) { S.custom = { gif: url, card: url, message: D.sheet.custom_message, fromFaces: true }; }
      renderKeep();
    });
  }
  function artBlock(desk) {
    if (!S.faces) { return ''; }
    var chips = FP.styles.map(function (st) { return '<button type="button" class="fp-chip' + (S.artStyle === st.key ? ' on' : '') + '" data-artstyle="' + st.key + '">' + esc(st.name) + '</button>'; }).join('');
    var prev = S.art ? '<div class="fa-prev"><img alt="" src="' + S.art.src + '"></div><div class="fp-row"><button type="button" class="fp-chip strong" data-go="hang">' + esc(FP.hang) + '</button>' +
      '<button type="button" class="fp-chip strong" data-go="artsticker">' + esc(FP.art_sticker) + '</button></div>' : '';
    var wall = S.walls ? '<div class="fa-wall' + (S.hangAnim ? ' drop' : '') + '"><img alt="" src="' + roomSrc(true) + '"></div><p class="fp-hint">' + esc(FP.hung) + '</p>' : '';
    return '<div class="fa"><span class="fp-label">' + esc(FP.art_label) + '</span><p class="fp-hint">' + esc(FP.art_note) + '</p><div class="fp-row">' + chips + '</div>' + prev + wall + '</div>';
  }
  function makeOwn() {
    var st = curSet(), text = (S.ownText || '').trim(); if (!st) { return; }
    if (!text) { text = SETW.maker_placeholder.split(': ').pop(); }
    var key = S.moment, feeling = feelingOf(text), W2 = 512, unit = 3;
    Promise.all([loadImg(st.art), loadImg('generated/kit/face-' + feeling + '.png'), document.fonts.load('700 56px "Pixelify Sans"')]).then(function (im) {
      var art = document.createElement('canvas'); art.width = art.height = W2;
      var x = art.getContext('2d'); x.imageSmoothingEnabled = false;
      x.drawImage(im[0], W2 / 16, 8, 128 * unit, 128 * unit);
      x.drawImage(im[1], W2 - 72 * unit - W2 / 32, W2 - 72 * unit - Math.round(W2 / 7), 72 * unit, 72 * unit);
      var size = 56; x.font = '700 ' + size + 'px "Pixelify Sans"';
      while (x.measureText(text).width > W2 - 60) { size -= 4; x.font = '700 ' + size + 'px "Pixelify Sans"'; }
      x.textAlign = 'center'; x.textBaseline = 'middle'; x.lineJoin = 'round';
      x.lineWidth = 16; x.strokeStyle = '#FFF8EA'; x.strokeText(text, W2 / 2, W2 - 62);
      x.fillStyle = '#2B1E1C'; x.fillText(text, W2 / 2, W2 - 62);
      var sil = document.createElement('canvas'); sil.width = sil.height = W2;     // the white sticker edge
      var y = sil.getContext('2d'); y.drawImage(art, 0, 0); y.globalCompositeOperation = 'source-in'; y.fillStyle = '#fff'; y.fillRect(0, 0, W2, W2);
      var out = document.createElement('canvas'); out.width = out.height = W2;
      var z = out.getContext('2d');
      for (var a = 0; a < 24; a++) { [10, 6].forEach(function (r) { z.drawImage(sil, Math.cos(a / 24 * 6.283) * r, Math.sin(a / 24 * 6.283) * r); }); }
      z.drawImage(art, 0, 0);
      var url = out.toDataURL('image/png'), id = 'my-' + key + '-' + Date.now().toString(36);
      MINE[key] = [{ id: id, label: text, src: url, clear: url, feeling: feeling }].concat(MINE[key] || []);
      S.extras.push(id); if (S.extras.length > 2) { S.extras.shift(); }
      var view = $('pa').querySelector('.sview, .site'), top = view ? view.scrollTop : 0;
      S.ownText = ''; renderA();
      view = $('pa').querySelector('.sview, .site'); if (view) { view.scrollTop = top; }
    });
  }
  function makeCustom(again) {
    var St = window.SoultiedStudio; if (!St) { return; }
    if (again) { S.look += 1; }
    S.making = true; renderA();
    St.fonts.then(function () {
      setTimeout(function () {
        var sp = St.read(S.prompt || D.sheet.caption_default, S.look);
        var a = S.faces ? faceCut(0, 256) : S.photos[0] && S.photos[0].img, b = S.faces ? faceCut(1, 256) : S.photos[1] && S.photos[1].img;
        if (a && b) { sp.photo = St.pair(a, b, 64, true); } else if (a || b) { sp.photo = St.pixelate(a || b, 64, true); }
        var frames = [];
        for (var f = 1; f <= 8; f++) { frames.push(St.indices(St.sticker(St.frame(sp, f), sp.caption, 2, 340))); }
        var bytes = St.gif(frames, 340, 340, St.palette, 14);
        var still = St.frame(sp, 0);
        var card = document.createElement('canvas'); card.width = 600; card.height = 600;
        var x = card.getContext('2d'); x.fillStyle = '#F4E8D0'; x.fillRect(0, 0, 600, 600); x.imageSmoothingEnabled = false;
        x.fillStyle = '#2B1E1C'; x.fillRect(46, 46, 520, 520); x.fillStyle = '#FFF8EA'; x.fillRect(30, 30, 520, 520);
        x.fillStyle = '#2B1E1C'; x.fillRect(58, 58, 464, 384); x.drawImage(still, 0, 10, 128, 106, 62, 62, 456, 376);
        x.font = '700 34px "Pixelify Sans"'; x.textAlign = 'center'; x.fillText(sp.caption, 290, 490); x.font = '500 20px "Pixelify Sans"'; x.fillStyle = '#7A5A48'; x.fillText('soultied.app', 290, 526);
        if (S.custom && S.custom.gif && !S.custom.fromFaces) { URL.revokeObjectURL(S.custom.gif); }
        S.custom = { gif: URL.createObjectURL(new Blob([bytes], { type: 'image/gif' })), card: card.toDataURL('image/png'), message: sp.messages[0][1] + ' ' + D.sheet.custom_message.split('. ')[1] };
        S.making = false; renderA(); hint();
      }, 30);
    });
  }
  function loadPhoto(i, src) {
    var img = new Image();
    img.onload = function () { S.photos[i] = { img: img, src: src }; S.custom = null; renderA(); };
    img.src = src;
  }

  // Desktop: click the smaller screen to bring it forward.
  document.addEventListener('click', function (e) {
    if (!DESK) { return; }
    var slot = e.target.closest('.dk-slot.small');
    if (slot && !e.target.closest('button')) { S.focus = slot.id === 'pa' ? 'a' : 'r'; deskLayout(); }
  });
  document.addEventListener('click', function (e) {
    var t = e.target.closest('button'); if (!t || t.disabled) { return; }
    if (t.id === 'restart') { S = fresh(); render(); return; }
    if (t.hasAttribute('data-step')) {
      var target = JUMP[+t.getAttribute('data-step')];
      if (isCustom() && !S.custom && STEP_OF[target] > 0) { S.moment = 'movie'; }
      S.sub = ''; S.rohanPick = null; S.aanyaPick = null; S.turn = 'r'; S.jar = fresh().jar; S.wchat = []; S.dayPick = null; S.weekDone = 2;
      if (target === 'first') { startFirst(); } else { go(target); }
      return;
    }
    if (t.hasAttribute('data-pickmoment')) {
      var pk = t.getAttribute('data-pickmoment'); pickMoment(pk); S.lib = false;
      if (SETS[pk]) { S.page = 'detail'; S.share = false; go('alone'); scrollTopA(); } else { S.page = null; S.share = false; go('sheet'); }
      return;
    }
    if (t.hasAttribute('data-msg')) {                       // in place, no re-render: no blink
      S.msg = +t.getAttribute('data-msg');
      $('pa').querySelectorAll('[data-msg]').forEach(function (b) { b.classList.toggle('on', b === t); });
      $('pa').querySelectorAll('.pnote').forEach(function (n) { n.textContent = noteOf(moment(S.moment)); });
      return;
    }
    if (t.hasAttribute('data-nav')) {
      if (!$('pa').contains(t) || (S.state !== 'alone' && S.state !== 'sheet')) { return; }
      var navTo = t.getAttribute('data-nav'); S.share = false; S.page = navTo === 'play' || navTo === 'watch' ? navTo : null; S.lib = false; go('alone'); return;
    }
    if (t.hasAttribute('data-kind')) {
      var to = t.getAttribute('data-kind');
      if (to !== kindOf()) { pickMoment(to === 'games' ? (S.lastGame || 'game-fireflies') : to === 'watch' ? (S.lastWatch || 'watch-cosy') : (S.lastMoment || 'movie')); renderA(); hint(); }
      return;
    }
    if (t.hasAttribute('data-libtab')) { S.libTab = t.getAttribute('data-libtab'); syncLib(); return; }
    if (t.hasAttribute('data-app')) {
      // only the ring and the line under the icons change, so nothing else is redrawn (no blink)
      S.app = t.getAttribute('data-app');
      $('pa').querySelectorAll('[data-app]').forEach(function (b) { b.classList.toggle('on', b.getAttribute('data-app') === S.app); });
      $('pa').querySelectorAll('.how').forEach(function (p) { p.textContent = ACT.how[S.app] || ''; });
      return;
    }
    if (t.hasAttribute('data-moment')) { pickMoment(t.getAttribute('data-moment')); renderA(); hint(); return; }
    if (t.hasAttribute('data-extra')) {
      var id = t.getAttribute('data-extra'), at = S.extras.indexOf(id);
      if (at >= 0) { S.extras.splice(at, 1); } else { S.extras.push(id); if (S.extras.length > 2) { S.extras.shift(); } }
      if (S.lib) { syncLib(); } else if (S.share && curSet()) { syncPicks(); } else { renderA(); }
      return;
    }
    if (t.hasAttribute('data-wline')) { wsay(t.getAttribute('data-side'), { text: RM.lines[+t.getAttribute('data-wline')] }); return; }
    if (t.hasAttribute('data-wstk')) {
      var wid = t.getAttribute('data-wstk'), tr = roomTray(), hit = tr.faces.concat(tr.stickers).filter(function (x) { return x.id === wid; })[0];
      if (hit) { wsay(t.getAttribute('data-side'), { src: hit.clear || hit.src }); }
      return;
    }
    if (t.hasAttribute('data-wsend')) {
      var sd2 = t.getAttribute('data-wsend'), inp = $('wr-in-' + sd2);
      if (inp && inp.value.trim()) { wsay(sd2, { text: inp.value.trim().slice(0, 120) }); inp.value = ''; }
      return;
    }
    if (t.hasAttribute('data-artstyle')) {
      S.artStyle = t.getAttribute('data-artstyle'); var cv = makeArt(S.artStyle); S.art = { canvas: cv, src: cv.toDataURL('image/png') }; renderKeep(); return;
    }
    if (t.hasAttribute('data-svc')) { S.svc = +t.getAttribute('data-svc'); renderKeep(); return; }
    if (t.hasAttribute('data-packpick')) {
      var pid = t.getAttribute('data-packpick'), pat = S.packPick.indexOf(pid);
      if (pat >= 0) { S.packPick.splice(pat, 1); } else { S.packPick.push(pid); if (S.packPick.length > 3) { S.packPick.shift(); } }
      $('pa').querySelectorAll('[data-packpick]').forEach(function (b) { b.classList.toggle('on', S.packPick.indexOf(b.getAttribute('data-packpick')) >= 0); });
      return;
    }
    if (t.hasAttribute('data-chip')) { S.prompt = t.getAttribute('data-chip'); S.custom = null; renderA(); return; }
    if (t.hasAttribute('data-react')) {
      var icon = t.getAttribute('data-react'), from = t.getAttribute('data-from');
      document.querySelectorAll('.watch2').forEach(function (w) {
        var sp = document.createElement('span'); sp.className = 'float'; sp.style.left = (15 + Math.random() * 65) + '%';
        sp.innerHTML = pix(icon) + '<em>' + esc(from) + '</em>'; w.appendChild(sp); setTimeout(function () { sp.remove(); }, 1900);
      });
      return;
    }
    if (t.hasAttribute('data-pick')) {
      var i = +t.getAttribute('data-pick');
      if (t.getAttribute('data-side') === 'r') { S.rohanPick = i; } else { S.aanyaPick = i; S.sub = 'reveal'; setTimeout(function () { if (S.state === 'first') { S.state = 'end'; render(); } }, 2600); }
      render(); return;
    }
    if (t.hasAttribute('data-cell')) {
      S.jar[+t.getAttribute('data-cell')] = t.getAttribute('data-side');
      S.turn = S.turn === 'r' ? 'a' : 'done';
      render();
      if (S.turn === 'done') { setTimeout(function () { if (S.state === 'first') { S.state = 'end'; render(); } }, 1400); }
      return;
    }
    if (t.hasAttribute('data-day')) {
      S.dayPick = +t.getAttribute('data-day'); S.weekDone = 3; S.state = 'answered'; render(); return;
    }
    var act = t.getAttribute('data-go');
    if (act === 'sheet') { go('sheet'); }
    if (act === 'send') { go('sent'); }
    if (act === 'chat') { S.snapOpen = false; go('chat'); }
    if (act === 'lib') { S.lib = true; S.libOpen = true; renderA(); S.libOpen = false; return; }
    if (act === 'libclose') { S.lib = false; renderA(); return; }
    if (act === 'snap') { S.snapOpen = true; renderR(); hint(); }
    if (act === 'landing') { go('landing'); }
    if (act === 'join') { go('joining'); }
    if (act === 'start') { startFirst(); }
    if (act === 'day2') { go('day2'); }
    if (act === 'day2open') { go('day2open'); }
    if (act === 'make') { makeCustom(false); }
    if (act === 'own') { makeOwn(); }
    if (act === 'share') { S.share = true; S.page = null; S.copied = false; go('sheet'); scrollTopA(); }
    if (act === 'detail') { S.share = false; S.lib = false; S.page = 'detail'; go('alone'); scrollTopA(); }
    if (act === 'back') { S.share = false; S.page = backTo(); go('alone'); }
    if (act === 'sharelink') {
      var lm = moment(S.moment), url = lm.links.messages || lm.links.whatsapp;
      try { navigator.clipboard.writeText(url); } catch (err) { /* the page still says it was copied in the demo */ }
      S.copied = true; $('pa').querySelectorAll('.gd-copied').forEach(function (n) { n.classList.add('on'); });
    }
    if (act === 'remake') { makeCustom(true); }
    if (act === 'wdone') { if (S.state === 'first') { S.state = 'end'; render(); } return; }
    if (act === 'notmoved') { S.notMoved = !S.notMoved; renderKeep(); return; }
    if (act === 'wpaste') { S.wlink = W.sample_link; renderKeep(); return; }
    if (act === 'wput' || act === 'watchinvite') {        // he isn't here yet, so putting something on starts the invite
      pickMoment(act === 'wput' ? 'watch-link' : 'watch-cosy'); S.share = true; S.page = null; S.copied = false; go('sheet'); scrollTopA(); return;
    }
    if (act === 'couplesample' && window.STUDIO) { loadCouple(STUDIO.couple.src, STUDIO.couple.faces); }
    if (act === 'facepack') { makePack(); }
    if (act === 'hang') { hangArt(); }
    if (act === 'artsticker') { artSticker(); }
    if (act === 'samples' && window.STUDIO) { loadPhoto(0, STUDIO.samples[0]); loadPhoto(1, STUDIO.samples[1]); }
  });
  document.addEventListener('input', function (e) { if (e.target.id === 'wt-link') { S.wlink = e.target.value; var pb = document.querySelector('[data-go="wput"]'); if (pb) { pb.disabled = !S.wlink; } } if (e.target.id === 'mk-prompt') { S.prompt = e.target.value; } if (e.target.id === 'own-text') { S.ownText = e.target.value; } });
  document.addEventListener('keydown', function (e) {
    if (e.target.id && e.target.id.indexOf('wr-in-') === 0 && e.key === 'Enter') { e.preventDefault(); var sd3 = e.target.getAttribute('data-side'); if (e.target.value.trim()) { wsay(sd3, { text: e.target.value.trim().slice(0, 120) }); e.target.value = ''; } return; } if (e.target.id === 'own-text' && e.key === 'Enter') { e.preventDefault(); makeOwn(); } });
  document.addEventListener('change', function (e) {
    var t = e.target;
    if (t.hasAttribute && t.hasAttribute('data-couple') && t.files && t.files[0]) { loadCouple(URL.createObjectURL(t.files[0])); return; }
    if (!t.hasAttribute || !t.hasAttribute('data-photo') || !t.files || !t.files[0]) { return; }
    loadPhoto(+t.getAttribute('data-photo'), URL.createObjectURL(t.files[0]));
  });

  // Opened from a game in the app (activation.html#game-tug): start on the invite, with that game picked.
  var fromApp = decodeURIComponent((location.hash || '').slice(1));
  if (/^(game|watch)-/.test(fromApp) && moment(fromApp).key === fromApp) { pickMoment(fromApp); S.state = 'sheet'; S.share = true; }
  $('ad-title').textContent = DESK ? D.desktop.title : D.title;
  $('restart').textContent = '↺ ' + D.restart;
  render();
})();
