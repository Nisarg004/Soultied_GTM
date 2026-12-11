/* The Soultied prototype as a guided story: one step per screen, Back and Next to move.
   Left: what Aanya or Rohan sees. Right: what is happening, and what our GTM machine does.
   Drafts come from window.GTM (prototype/generated/data.js, built from the demo database). */
(function () {
  var GTM = window.GTM || {};
  // The live founder console. Default port 8501 (make demo); open with ?console=8511 to use another.
  var port = (new URLSearchParams(location.search).get('console') || '8501').replace(/\D/g, '') || '8501';
  var CONSOLE = 'http://127.0.0.1:' + port;

  var screen = document.getElementById('screen');
  var guide = document.getElementById('guide');
  var stages = document.getElementById('stages');
  var bg = document.getElementById('scene');

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  // ---------- Pieces the steps are built from ----------
  function room(name) { return { bg: name }; }

  function email(code, to) {
    var m = GTM[code];
    if (!m) { return '<div class="card"><p>Run <code>make prototype</code> to load the drafts.</p></div>'; }
    return '<figure class="device">' + label('✉', to + "'s email", 'from Soultied, approved by a person') +
      '<div class="inbox"><div class="inbox-bar">✉ ' + esc(to) + "'s inbox</div>" +
      '<div class="mail"><p class="from"><strong>Soultied</strong> · to ' + esc(to) + '</p>' +
      '<p class="subj">' + esc(m.subject) + '</p>' +
      '<p class="body">' + esc(m.text) + '</p>' +
      (m.share_text ? '<div class="share"><p class="share-label">Ready to copy and send to your person</p><p>' + esc(m.share_text) + '</p></div>' : '') +
      (m.card ? '<img alt="A picture of the room to send along" src="generated/' + esc(m.card) + '">' : '') +
      '</div></div></figure>';
  }

  function inApp(code) {
    var m = GTM[code] || {};
    return '<div class="toast"><p>' + esc(m.card_line) + '</p><span class="btn small">Open</span></div>';
  }

  // A small label above each device, so it's clear whose screen we are looking at.
  function label(icon, who, what) {
    return '<p class="device-label"><span class="device-icon">' + icon + '</span><strong>' + esc(who) + '</strong> · ' + esc(what) + '</p>';
  }

  // A website in a clean browser window: a title bar with the address, then the page.
  function laptop(who, url, src, title) {
    return '<figure class="device">' + label('🌐', who, url) +
      '<div class="browser"><div class="browser-bar"><span class="dots"><i></i><i></i><i></i></span>' +
      '<span class="address">🔒 ' + esc(url) + '</span><span class="dots-space"></span></div>' +
      '<iframe title="' + esc(title) + '" src="' + esc(src) + '"></iframe></div></figure>';
  }

  // Rohan's invite page, in his browser.
  function browser(variant) {
    return laptop("Rohan's browser", 'soultied.app/join/demo-aanya-rohan', 'generated/doorway_' + variant + '.html',
                  'The page Rohan sees, version ' + variant);
  }

  // Aanya's invite kit page, in her browser.
  function kitWindow() {
    return laptop("Aanya's browser", 'soultied.app/invite-kit', 'generated/kit/index.html', "Aanya's WhatsApp invite kit");
  }

  // iPhone status bar icons: signal, Wi-Fi and battery, drawn in white.
  var STATUS_ICONS =
    '<svg width="18" height="11" viewBox="0 0 18 11" aria-hidden="true"><rect x="0" y="7" width="3" height="4" rx="1"/><rect x="5" y="5" width="3" height="6" rx="1"/>' +
    '<rect x="10" y="2.5" width="3" height="8.5" rx="1"/><rect x="15" y="0" width="3" height="11" rx="1"/></svg>' +
    '<svg width="16" height="11" viewBox="0 0 16 11" aria-hidden="true"><path d="M8 2.2c2.3 0 4.4.9 6 2.4l1.2-1.2A10 10 0 0 0 8 .5 10 10 0 0 0 .8 3.4L2 4.6a8.4 8.4 0 0 1 6-2.4z"/>' +
    '<path d="M8 5.6c1.4 0 2.6.5 3.6 1.4l1.2-1.2A6.6 6.6 0 0 0 8 3.9a6.6 6.6 0 0 0-4.8 1.9L4.4 7A5 5 0 0 1 8 5.6z"/><path d="M8 9.2 10.2 7a3.2 3.2 0 0 0-4.4 0z"/></svg>' +
    '<svg width="26" height="12" viewBox="0 0 26 12" aria-hidden="true"><rect x=".5" y=".5" width="22" height="11" rx="3" fill="none" stroke="currentColor" opacity=".5"/>' +
    '<rect x="2" y="2" width="16" height="8" rx="1.5"/><rect x="23.5" y="4" width="2" height="4" rx="1" opacity=".5"/></svg>';

  // WhatsApp's current iOS look: a see-through header with floating round buttons, and a floating input bar.
  var WA_ICONS = {
    back: '<svg viewBox="0 0 24 24"><path d="M15 5l-7 7 7 7" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    video: '<svg viewBox="0 0 24 24"><rect x="2.5" y="6" width="13" height="12" rx="3" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M15.5 10.5l5-3v9l-5-3z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></svg>',
    call: '<svg viewBox="0 0 24 24"><path d="M6.6 3.5l2.6 3.2-1.6 2.4a12 12 0 0 0 7.3 7.3l2.4-1.6 3.2 2.6-1.6 3a3 3 0 0 1-3 1.1A17 17 0 0 1 2.5 8.1a3 3 0 0 1 1.1-3z" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/></svg>',
    more: '<svg viewBox="0 0 24 24"><circle cx="5" cy="12" r="1.8"/><circle cx="12" cy="12" r="1.8"/><circle cx="19" cy="12" r="1.8"/></svg>',
    plus: '<svg viewBox="0 0 24 24"><path d="M12 5v14M5 12h14" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>',
    sticker: '<svg viewBox="0 0 24 24"><path d="M5 4h14a1 1 0 0 1 1 1v8.5L13.5 20H5a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1z M13.5 20v-5.5a1 1 0 0 1 1-1H20" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/></svg>',
    camera: '<svg viewBox="0 0 24 24"><path d="M4 8h3l2-2.5h6L17 8h3a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9a1 1 0 0 1 1-1z" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/><circle cx="12" cy="13" r="3.5" fill="none" stroke="currentColor" stroke-width="1.7"/></svg>',
    mic: '<svg viewBox="0 0 24 24"><rect x="9" y="3" width="6" height="11" rx="3" fill="currentColor"/><path d="M6 11a6 6 0 0 0 12 0M12 17v4" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>'
  };
  function waTop(name) {
    return '<div class="wa-top"><span class="glass round">' + WA_ICONS.back + '</span>' +
      '<span class="wa-avatar">' + esc(name.charAt(0)) + '</span><strong class="wa-name">' + esc(name) + '</strong>' +
      '<span class="glass pill">' + WA_ICONS.video + WA_ICONS.call + WA_ICONS.more + '</span></div>';
  }
  function waBottom() {
    return '<div class="wa-bottom"><span class="glass round">' + WA_ICONS.plus + '</span>' +
      '<span class="glass field">' + WA_ICONS.sticker + '</span><span class="glass round">' + WA_ICONS.camera + '</span>' +
      '<span class="wa-mic">' + WA_ICONS.mic + '</span></div>';
  }

  // Rohan's WhatsApp chat with Aanya, on a phone, in a plain chat window (no WhatsApp logo, in line with the brand rules).
  function chat() {
    var K = window.KIT || { message: '', link: '', preview: {} };
    return '<figure class="device">' + label('📱', "Rohan's phone", 'WhatsApp chat with Aanya') +
      '<div class="iphone"><span class="btn-action"></span><span class="btn-vol-up"></span><span class="btn-vol-down"></span>' +
      '<span class="btn-power"></span><div class="iphone-screen"><div class="status"><span class="clock">21:07</span>' +
      '<span class="island"><i></i></span><span class="icons">' + STATUS_ICONS + '</span></div>' +
      '<div class="chat wa">' + waTop('Aanya') + '<div class="chat-body">' +
      '<div class="msg in media"><img alt="A looping clip of Aanya\'s pixel room" src="generated/kit/room-clip.gif">' +
      '<span class="play">▶ 0:09</span><span class="time">21:04</span></div>' +
      '<div class="msg in"><a class="preview"><img alt="" src="generated/doorway_card.png">' +
      '<strong>' + esc(K.preview.title) + '</strong><span>' + esc(K.preview.description) + '</span><em>soultied.app</em></a>' +
      '<p>' + esc(K.message) + ' <u>' + esc(K.link) + '</u></p><span class="time">21:04</span></div>' +
      '<div class="msg in sticker"><img alt="Sticker: Saved you a seat!" src="generated/kit/sticker-wave.png"><span class="time">21:05</span></div>' +
      '<div class="msg out"><p>Wait, you made us a room? Okay, this is really cute.</p><span class="time">21:06 <i class="ticks">✓✓</i></span></div>' +
      '<div class="msg out sticker"><img alt="Moving sticker: Thinking of you" src="generated/kit/moving-heart.gif"><span class="time">21:07 <i class="ticks">✓✓</i></span></div>' +
      '<div class="day">Later that night</div>' +
      '<div class="msg in"><img class="card-img" alt="Good night card from Aanya" src="generated/kit/card-night-square.png">' +
      '<p>' + esc(K.night) + ' <u>' + esc(K.night_link) + '</u></p><span class="time">23:41</span></div>' +
      '<div class="msg in sticker"><img alt="Moving sticker: Sleep well" src="generated/kit/moving-night.gif"><span class="time">23:41</span></div>' +
      '</div>' + waBottom() + '</div><div class="home-bar"></div></div></div></figure>';
  }

  // ---------- Activation: share a moment to an app ----------
  var ACT = window.ACT || { apps: {}, how: {}, moments: [] };
  var pick = { act: 'movie', app: 'instagram', tab: 'feelings', extras: ['fm-love'] };
  var TABS = { yours: (window.STUDIO && STUDIO.yours_tab) || 'Yours', feelings: 'Feelings', notes: 'Notes', stickers: 'Stickers', gifs: 'GIFs', cards: 'Cards' };
  // What Aanya made in the Studio (studio.html), kept on this device only.
  function yours() { try { return JSON.parse(localStorage.getItem('soultied.studio.v1') || '[]'); } catch (e) { return []; } }
  ACT.extras = ACT.extras || {};
  ACT.extras.yours = yours();
  window.addEventListener('storage', function (e) { if (e.key === 'soultied.studio.v1') { ACT.extras.yours = yours(); render(); } });
  function extra(id) {
    var all = [].concat(ACT.extras.yours, ACT.extras.feelings, ACT.extras.notes, ACT.extras.stickers, ACT.extras.gifs, ACT.extras.cards);
    for (var i = 0; i < all.length; i++) { if (all[i].id === id) { return all[i]; } }
    return null;
  }
  function moment(key) { for (var i = 0; i < ACT.moments.length; i++) { if (ACT.moments[i].key === key) { return ACT.moments[i]; } } return ACT.moments[0]; }
  function linkFor(m, app) { return m.links[app] || m.links.whatsapp; }
  function shortLink(url) { return url.replace('https://', '').replace(/&d=.*$/, ''); }

  function phone(who, what, inner, dark) {
    return '<figure class="device">' + label('📱', who, what) +
      '<div class="iphone small"><span class="btn-action"></span><span class="btn-vol-up"></span><span class="btn-vol-down"></span>' +
      '<span class="btn-power"></span><div class="iphone-screen' + (dark ? ' dark' : '') + '"><div class="status' + (dark ? ' clear' : '') + '"><span class="clock">21:07</span>' +
      '<span class="island"><i></i></span><span class="icons">' + STATUS_ICONS + '</span></div>' + inner +
      '<div class="home-bar"></div></div></div></figure>';
  }

  // Aanya's side: the invite sheet in the app. Pick a moment, pick an app.
  function shareSheet() {
    var tiles = ACT.moments.map(function (m) {
      return '<button type="button" class="tile' + (m.key === pick.act ? ' on' : '') + '" data-act="' + esc(m.key) + '">' +
        '<img alt="" src="' + esc(m.hook_png) + '"><span>' + esc(m.label) + '</span></button>';
    }).join('');
    var apps = Object.keys(ACT.apps).map(function (k) {
      return '<button type="button" class="appchip ' + esc(k) + (k === pick.app ? ' on' : '') + '" data-app="' + esc(k) + '">' +
        '<i aria-hidden="true">' + APP_GLYPH[k] + '</i>' + esc(ACT.apps[k]) + '</button>';
    }).join('');
    return phone("Aanya's phone", 'Soultied · invite', '<div class="sheet"><p class="sheet-eyebrow">Invite Rohan</p>' +
      '<h3>Pick a moment</h3><div class="tiles">' + tiles + '</div>' + picker() +
      '<h3>Send it with</h3><div class="appchips">' + apps + '</div>' +
      '<p class="sheet-how">' + esc(ACT.how[pick.app] || '') + '</p></div>');
  }
  // Stickers, GIFs and cards to send along with the moment. Tap to add or remove; up to three.
  function picker() {
    var tabs = Object.keys(TABS).map(function (k) {
      return '<button type="button" class="ptab' + (k === pick.tab ? ' on' : '') + '" data-tab="' + k + '">' + TABS[k] +
        ' <b>' + ACT.extras[k].length + '</b></button>';
    }).join('');
    ACT.extras.yours = yours();
    var make = pick.tab === 'yours' ? '<a class="pitem make" href="studio.html" target="_blank" rel="noopener"><span>＋</span>' +
      esc((window.STUDIO && STUDIO.yours_make) || 'Make your own') + '</a>' : '';
    var items = make + ACT.extras[pick.tab].map(function (x) {
      var on = pick.extras.indexOf(x.id) >= 0;
      return '<button type="button" class="pitem ' + pick.tab + (on ? ' on' : '') + '" data-extra="' + esc(x.id) + '" title="' + esc(x.label) + '">' +
        '<img alt="' + esc(x.label) + '" src="' + esc(x.src) + '" loading="lazy">' + (on ? '<span class="tick">✓</span>' : '') + '</button>';
    }).join('');
    return '<h3>Add stickers, GIFs or cards</h3><div class="ptabs">' + tabs + '</div><div class="pgrid ' + pick.tab + '">' + items + '</div>' +
      '<p class="sheet-how">' + pick.extras.length + ' of 3 picked. They go out with the moment.</p>';
  }
  var APP_GLYPH = { whatsapp: '💬', snapchat: '⚡', instagram: '◎', copy: '🔗' };

  // Rohan's side: the same moment, as it lands in the app Aanya picked. The hook opens its page.
  function received() {
    var m = moment(pick.act), app = pick.app === 'copy' ? 'whatsapp' : pick.app, url = linkFor(m, app);
    function hookButton(src) {
      return '<button type="button" class="hook" data-open="' + esc(m.key) + '" aria-label="Tap the hook: ' + esc(m.hook) + '">' +
        '<img alt="" src="' + esc(src) + '"><span class="ping"></span></button>';
    }
    var hook = hookButton(m.hook_gif);
    var inner;
    if (app === 'whatsapp') {
      inner = '<div class="chat wa">' + waTop('Aanya') +
        '<div class="chat-body"><div class="msg in"><img class="card-img" alt="" src="' + esc(m.square) + '">' +
        '<p>' + esc(m.note) + ' <a class="hooklink" data-open="' + esc(m.key) + '">' + esc(shortLink(url)) + '</a></p><span class="time">21:06</span></div>' +
        '<div class="msg in sticker">' + hook + '<span class="time">21:06</span></div>' +
        pick.extras.map(function (id) {
          var x = extra(id);
          if (!x) { return ''; }
          if (id.charAt(0) === 'c' || id.charAt(0) === 'n') {
            return '<div class="msg in"><img class="card-img" alt="' + esc(x.label) + '" src="' + esc(x.src) + '"><p>' + esc(x.text) + '</p><span class="time">21:07</span></div>';
          }
          return '<div class="msg in sticker"><img alt="' + esc(x.label) + '" src="' + esc(x.src) + '"><span class="time">21:07</span></div>';
        }).join('') + '</div>' + waBottom() + '</div>';
    } else {
      var ig = app === 'instagram';
      inner = '<div class="story ' + esc(app) + '" style="background-image:url(' + esc(m.story) + ')">' +
        (ig ? '<div class="bars"><i class="full"></i><i class="run"></i><i></i></div>' : '') +
        '<div class="story-top"><span class="avatar">A</span><strong>' + (ig ? 'aanya' : 'Aanya') + '</strong><span>' + (ig ? '2m' : 'now') + '</span></div>' +
        '<div class="story-hook">' + hookButton(m.hook_webp) +
        (ig ? '<button type="button" class="linksticker" data-open="' + esc(m.key) + '">🔗 SOULTIED.APP</button>' : '') + '</div>' +
        (ig ? '' : '<button type="button" class="attach" data-open="' + esc(m.key) + '"><span>⌃</span>' + esc(m.label) + ' · soultied.app</button>') +
        pick.extras.map(function (id, i) {
          var x = extra(id);
          if (!x) { return ''; }
          return '<img class="story-extra n' + i + (/^[cn]/.test(id) ? ' card' : '') + '" alt="' + esc(x.label) + '" src="' + esc(x.clear || x.src) + '">';
        }).join('') +
        '<div class="story-reply"><span>' + (ig ? 'Send message' : 'Send a chat') + '</span><b>♡</b></div></div>';
    }
    return phone("Rohan's phone", ACT.apps[app] + ' · from Aanya', inner, app !== 'whatsapp');
  }

  function activationDuo() {
    return '<div class="duo">' + shareSheet() + '<div class="duo-arrow" aria-hidden="true"><span>lands on</span>→</div>' + received() + '</div>' +
      '<p class="duo-hint">Pick a moment and an app on Aanya\'s phone. Then <strong>tap the hook sticker</strong> on Rohan\'s phone.</p>';
  }

  // Rohan taps the hook: that moment's own page, in his browser.
  function landing() {
    var m = moment(pick.act), url = linkFor(m, pick.app === 'copy' ? 'whatsapp' : pick.app);
    var query = url.slice(url.indexOf('?'));
    var tabs = ACT.moments.map(function (x) {
      return '<button type="button" class="mtab' + (x.key === m.key ? ' on' : '') + '" data-act="' + esc(x.key) + '">' + esc(x.label) + '</button>';
    }).join('');
    return '<div class="mtabs">' + tabs + '</div>' +
      laptop("Rohan's browser", shortLink(url).replace('soultied.app/', 'soultied.app/') , m.page + query, m.heading);
  }

  function why(code) {
    var m = GTM[code];
    return m ? m.why : '';
  }

  // ---------- The story ----------
  // stage: which part of the funnel. left: what the person sees. title/story: what is happening.
  // machine: what our GTM machine does at this moment, in plain words.
  var STEPS = [
    { stage: 'Start', bg: 'room_alone', title: 'Meet Soultied',
      left: '<div class="card"><p class="eyebrow">Our place · for two</p><h1>Soultied</h1>' +
        '<p><strong>A little place for the two of you.</strong></p>' +
        '<p>A daily letter, games for two, a record player and movie nights.</p>' +
        '<div class="row"><span class="btn" data-next>Build our place →</span><span class="btn ghost">I have an invite</span></div></div>',
      story: 'Soultied is an app for couples who live apart. They share one cosy pixel room: a couch for two, a daily letter, games and movie nights.',
      machine: 'Our job: help more couples end up <strong>on that couch together</strong>. Follow one fictional couple, Aanya and Rohan, from start to finish.',
      tip: 'Press Next, or use the → key.' },

    { stage: 'Seat', bg: 'room_alone', title: 'Aanya builds a room',
      left: '<div class="card"><p class="eyebrow">Build our place</p><h1>Your seat first.</h1>' +
        '<p>Make your character. Then send your person the second seat.</p>' +
        '<p class="label">Your first name</p><div class="input">Aanya</div>' +
        '<div class="row"><span class="btn" data-next>Build our place →</span></div></div>',
      story: 'Aanya signs up and builds a room. The second seat on the couch is for Rohan, but he can only get in through a link Aanya sends him.',
      machine: 'The app tells our machine "a room was built". From now on it <strong>watches</strong> this couple. It does nothing yet.' },

    { stage: 'Seat', bg: 'room_alone', title: 'The problem: one empty seat',
      left: '<div class="card"><p class="eyebrow">Your place is ready</p><h1>One seat is still empty.</h1>' +
        '<p>The second seat is for your person. They can\'t see the room until you send this link.</p>' +
        '<div class="invite">soultied.app/join/demo-aanya-rohan</div></div>',
      story: 'This is where most couples get stuck. In the case data, <strong>57% of rooms never get their second person</strong> (840 of 1,464).',
      machine: 'This is the moment our machine focuses on most. It helps from both sides: <strong>Aanya</strong>, who sends the invite, and <strong>the page Rohan lands on</strong>.' },

    { stage: 'Seat', duo: true, title: 'Aanya taps Invite',
      story: 'Instead of a bare link, Aanya <strong>picks a moment</strong> (a seat on the couch, movie night, a game, the daily letter, a good night) and <strong>the app she already uses with Rohan</strong>: WhatsApp, Snapchat or Instagram. Try it: every pick changes what lands on Rohan\'s phone.',
      machine: 'Each moment comes with a <strong>hook sticker</strong> made to sit on the app\'s own link sticker, and its own link, tagged with the moment and the app. So the team sees <strong>which moment on which app</strong> brings partners in, without knowing who anyone is. Aanya posts it herself; Soultied never messages Rohan.' },

    { stage: 'Seat', land: true, title: 'Rohan taps the hook',
      story: 'One tap on the hook opens <strong>that moment\'s own page</strong>, not a generic sign-up: "Aanya saved you the popcorn seat", the scene in their room\'s pixel art, Aanya\'s note, three short steps and one button. At the bottom, more moments to do together, each one another hook.',
      machine: 'The page keeps where Rohan came from (the app and the moment), so his first seat is counted against the right hook. In this demo, <strong>the button skips Google sign-in</strong> and drops him straight onto the couch.' },

    { stage: 'Seat', kit: true, title: 'Don\'t just send a link. Send the room.',
      story: 'A bare link is easy to ignore. So Aanya gets a WhatsApp invite kit: <strong>a clip of their room, a message in five vibes (sweet, flirty, playful, movie night, short), 14 stickers, 9 moving stickers and 5 cards</strong>. She picks one, makes it hers and taps <strong>Send on WhatsApp</strong>.',
      machine: 'The clip, stickers and cards are drawn from the room\'s own pixel art, once per character look, then reused. So <strong>the cost stays flat and there are no real photos</strong>. Aanya sends it herself; Soultied never messages Rohan.' },

    { stage: 'Seat', chat: true, title: 'Rohan gets it on WhatsApp',
      story: 'This is what lands in Rohan\'s chat: the room on a loop, Aanya\'s note with the link, and a sticker. He sends one back. Later she sends a good-night card. <strong>Scroll the phone</strong> to see it all.',
      machine: 'Stickers and moving stickers keep them talking, but WhatsApp stickers can\'t carry a link. <strong>The cards and messages do</strong>, and each card\'s link has its own tag, so the team can see which card brings the most partners in, without knowing who they are.' },

    { stage: 'Seat', email: ['S0', 'Aanya'], title: 'If Aanya forgets: a nudge after 21 hours',
      story: 'Some people build a room and never send the invite. Maybe they got busy, or didn\'t know what to say.',
      machine: 'Our machine writes Aanya a friendly email, with a message she can copy and send to Rohan. <strong>A person on the Soultied team approves it first.</strong>',
      code: 'S0' },

    { stage: 'Seat', email: ['S1', 'Aanya'], title: '6 hours later: Rohan hasn\'t come in',
      story: 'Rohan saw the link but didn\'t tap it. A bare link doesn\'t say much.',
      machine: 'Our machine gives Aanya a warmer message that says what\'s waiting for Rohan. <strong>We only ever write to Aanya.</strong> Rohan hasn\'t joined, so we never contact him.',
      code: 'S1' },

    { stage: 'Seat', phone: 'A', title: 'What Rohan sees today',
      story: 'When Rohan taps the link, today\'s page is a sign-in wall. It doesn\'t say who invited him, doesn\'t show the room and has no plan. Many partners leave here.',
      machine: 'This is the real page on soultied.app today. We keep it, word for word, as the <strong>"before"</strong> version for a fair comparison.' },

    { stage: 'Seat', phone: 'C', title: 'Our new page for Rohan',
      story: 'Our page says <strong>"Aanya saved you a seat"</strong>, shows the room, and suggests a first night in Rohan\'s own time zone. He can peek at a demo room before signing in.',
      machine: 'We test it fairly: 80% of invites get the new page, 20% keep the old one. Each week the numbers say whether to keep it, drop it or keep testing. <strong>The page doesn\'t track Rohan.</strong>' },

    { stage: 'Seat', email: ['S2', 'Aanya'], title: 'Another idea: start with a movie',
      story: 'If Rohan still hasn\'t come in after 2 days, there\'s an easier first step: a movie night. It needs no account.',
      machine: 'Our machine suggests a watch party to Aanya. If nothing works after 5 days, it sends <strong>one last gentle note, then stops</strong>. No nagging.',
      code: 'S2' },

    { stage: 'Week 1', bg: 'room_together', title: 'Rohan takes his seat',
      left: inApp('W1'),
      story: 'Rohan joins. Both seats are taken, and now the goal is a good first week together.',
      machine: 'In the room, our machine shows a small tip: open today\'s letter together. On days 2 to 7 it suggests a game, a movie night, keeping the fire going and a one-week recap. <strong>A tip stops as soon as they\'ve done that thing.</strong>',
      code: 'W1' },

    { stage: 'Keep', email: ['K1', 'Aanya'], title: 'Week 2: they want more',
      story: 'Aanya and Rohan are playing almost every day and hit the free limit on games.',
      machine: 'That\'s the right moment for an honest Plus offer: what it costs, that one pays and both get it, and that free still works. <strong>No pressure, no countdowns.</strong> If a couple goes quiet for a week, they get one friendly hello, never more.',
      code: 'K1' },

    { stage: 'Team', console: true, title: 'A person approves every message',
      story: 'Every email and tip you saw waits in this queue. The Soultied founder reads it and approves or rejects it, in about 10 minutes a day.',
      machine: 'Nothing goes out automatically. This is the live console from the running demo. Press <strong>A</strong> to approve and <strong>X</strong> to reject.' },

    { stage: 'Done', summary: true, title: 'The whole flow on one page',
      story: 'That\'s the full journey: a room is built, Aanya invites Rohan on WhatsApp, our machine helps if he doesn\'t come in, our new page welcomes him, and small, honest nudges help them settle in.',
      machine: 'In the simulation, the full machine raises second seats from <strong>42.4% to 48.7%</strong> and whole couples from <strong>272 to 356</strong> over 8 weeks. These are simulated results, with assumptions stated in the repo.' }
  ];

  var STAGES = ['Start', 'Seat', 'Week 1', 'Keep', 'Team', 'Done'];
  var STAGE_NAMES = { 'Start': 'Start', 'Seat': 'Get both seats', 'Week 1': 'First week', 'Keep': 'Stay & upgrade', 'Team': 'Team approves', 'Done': 'Summary' };

  function summary() {
    var boxes = [['A room is built', 'Aanya signs up'], ['Share a moment', 'Movie night, a game or a letter, on WhatsApp, Snapchat or Instagram, with a hook sticker'],
                 ['Help Aanya invite', 'Friendly emails, approved by a person'],
                 ['Welcome Rohan', 'A new page that says who invited him'], ['A good first week', 'Small tips in the room'],
                 ['Stay & upgrade', 'An honest Plus offer at the right time']];
    return '<div class="card wide"><p class="eyebrow">Aanya and Rohan, start to finish</p><div class="flow">' +
      boxes.map(function (b, i) {
        return (i ? '<div class="arrow">→</div>' : '') + '<div class="box"><strong>' + esc(b[0]) + '</strong><span>' + esc(b[1]) + '</span></div>';
      }).join('') + '</div>' +
      '<p class="label" style="margin-top:18px">Rules we never break</p><ul class="rules">' +
      '<li>A person approves every message.</li><li>We never contact a partner who hasn\'t joined.</li>' +
      '<li>No guilt, no hype, no countdowns.</li><li>Nothing is posted publicly by a robot.</li></ul>' +
      '<div class="row"><span class="btn" data-restart>Start again</span></div></div>';
  }

  // ---------- Rendering ----------
  var at = Math.max(0, Math.min(STEPS.length - 1, (parseInt(location.hash.slice(1), 10) || 1) - 1));

  function go(i) {
    at = Math.max(0, Math.min(STEPS.length - 1, i));
    if (location.hash !== '#' + (at + 1)) { history.replaceState(null, '', '#' + (at + 1)); }
    render();
  }

  function render() {
    var s = STEPS[at];
    // Background: the room only behind room scenes.
    bg.style.backgroundImage = s.bg ? 'url(generated/' + s.bg + '.png)' : 'none';
    document.body.classList.toggle('plain', !s.bg);

    var left = s.left || '';
    if (s.email) { left = email(s.email[0], s.email[1]); }
    if (s.phone) { left = browser(s.phone); }
    if (s.kit) { left = kitWindow(); }
    if (s.chat) { left = chat(); }
    if (s.duo) { left = activationDuo(); }
    if (s.land) { left = landing(); }
    if (s.console) {
      left = laptop('The Soultied team', '127.0.0.1 · founder console', CONSOLE + '/Queue', 'Founder console') +
        '<p class="small center">Blank? Start the demo first (<code>make demo</code>), then reload.</p>';
    }
    if (s.summary) { left = summary(); }
    screen.innerHTML = left;
    screen.querySelectorAll('iframe').forEach(function (f) { f.addEventListener('load', function () { skipSignIn(f); }); });

    var stageIndex = STAGES.indexOf(s.stage);
    stages.innerHTML = STAGES.map(function (name, i) {
      var cls = i < stageIndex ? 'done' : (i === stageIndex ? 'on' : '');
      return '<button class="' + cls + '" data-stage="' + esc(name) + '">' + esc(STAGE_NAMES[name]) + '</button>';
    }).join('<span class="sep">›</span>');

    guide.innerHTML =
      '<p class="count">Step ' + (at + 1) + ' of ' + STEPS.length + '</p>' +
      '<div class="bar"><span style="width:' + Math.round((at + 1) / STEPS.length * 100) + '%"></span></div>' +
      '<h2>' + esc(s.title) + '</h2>' +
      '<p class="story">' + s.story + '</p>' +
      '<div class="machine"><p class="machine-label">⚙ What our machine does</p><p>' + s.machine + '</p>' +
      (s.code ? '<p class="trigger">Why now: ' + esc(why(s.code)) + '</p>' : '') + '</div>' +
      (s.tip ? '<p class="tip">' + esc(s.tip) + '</p>' : '') +
      '<div class="nav"><button class="btn ghost" id="back"' + (at === 0 ? ' disabled' : '') + '>← Back</button>' +
      (at < STEPS.length - 1 ? '<button class="btn" id="next">Next →</button>' : '<button class="btn" id="again">Start again</button>') + '</div>';

    var back = document.getElementById('back'), next = document.getElementById('next'), again = document.getElementById('again');
    back.onclick = function () { go(at - 1); };
    if (next) { next.onclick = function () { go(at + 1); }; if (!document.body.classList.contains('notes-closed')) { next.focus({ preventScroll: true }); } }
    if (again) { again.onclick = function () { go(0); }; }
  }

  // The notes panel is a toggle sidebar. Hidden, a small floating bar keeps Back, Next and the step count.
  var toggle = document.getElementById('toggle');
  function setNotes(open) {
    document.body.classList.toggle('notes-closed', !open);
    var words = open ? 'Hide notes (N)' : 'Show notes (N)';
    toggle.setAttribute('aria-label', words.replace(' (N)', ''));
    toggle.title = words;
    toggle.setAttribute('aria-expanded', String(open));
    try { localStorage.setItem('soultied-notes', open ? 'open' : 'closed'); } catch (err) { /* private mode */ }
  }
  toggle.onclick = function () { setNotes(document.body.classList.contains('notes-closed')); };
  var saved = null;
  try { saved = localStorage.getItem('soultied-notes'); } catch (err) { /* private mode */ }
  setNotes(saved !== 'closed');

  function stepWhere(test) { for (var i = 0; i < STEPS.length; i++) { if (test(STEPS[i])) { return i; } } return at; }

  // Demo only: buttons that would sign in with Google skip it and seat Rohan in the room.
  var SIGN_IN = /continue with google|take my seat|join movie night|make my move|answer the letter|say good night/i;
  function skipSignIn(frame) {
    var doc;
    try { doc = frame.contentDocument; } catch (err) { return; }
    if (!doc) { return; }
    doc.addEventListener('click', function (e) {
      var a = e.target.closest && e.target.closest('a, button');
      if (!a) { return; }
      var linksOut = a.tagName === 'A' && /^https?:/.test(a.getAttribute('href') || '');
      if (SIGN_IN.test(a.textContent) || (linksOut && a.classList.contains('btn'))) {
        e.preventDefault();
        flash('Demo: Google sign-in skipped');
        go(stepWhere(function (x) { return x.title === 'Rohan takes his seat'; }));
      }
    }, true);
  }
  function flash(words) {
    var el = document.createElement('p');
    el.className = 'flash'; el.setAttribute('role', 'status'); el.textContent = words;
    document.body.appendChild(el);
    setTimeout(function () { el.remove(); }, 2200);
  }

  document.addEventListener('click', function (e) {
    var p = e.target.closest ? e.target.closest('[data-act],[data-app],[data-open],[data-tab],[data-extra]') : null;
    if (p && screen.contains(p)) {
      if (p.hasAttribute('data-tab')) { pick.tab = p.getAttribute('data-tab'); render(); return; }
      if (p.hasAttribute('data-extra')) {
        var id = p.getAttribute('data-extra'), at2 = pick.extras.indexOf(id);
        if (at2 >= 0) { pick.extras.splice(at2, 1); } else { pick.extras.push(id); if (pick.extras.length > 3) { pick.extras.shift(); } }
        var keep = document.querySelector('.sheet') ? document.querySelector('.sheet').scrollTop : 0;
        render();
        var sheet = document.querySelector('.sheet'); if (sheet) { sheet.scrollTop = keep; }
        return;
      }
      if (p.hasAttribute('data-open')) { pick.act = p.getAttribute('data-open'); go(stepWhere(function (x) { return x.land; })); return; }
      if (p.hasAttribute('data-act')) { pick.act = p.getAttribute('data-act'); }
      if (p.hasAttribute('data-app')) { pick.app = p.getAttribute('data-app'); }
      render();
      return;
    }
    var t = e.target.closest ? e.target.closest('[data-next],[data-restart],[data-stage]') : null;
    if (!t) { return; }
    if (t.hasAttribute('data-next')) { go(at + 1); }
    if (t.hasAttribute('data-restart')) { go(0); }
    if (t.hasAttribute('data-stage')) {
      var name = t.getAttribute('data-stage');
      for (var i = 0; i < STEPS.length; i++) { if (STEPS[i].stage === name) { go(i); break; } }
    }
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'n' || e.key === 'N') { setNotes(document.body.classList.contains('notes-closed')); }
    if (e.key === 'ArrowRight') { go(at + 1); }
    if (e.key === 'ArrowLeft') { go(at - 1); }
  });
  window.addEventListener('hashchange', function () { go((parseInt(location.hash.slice(1), 10) || 1) - 1); });
  go(at);
})();
