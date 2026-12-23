// GPU card for Homepage (gethomepage). Loaded by Homepage from its config folder; no build step.
//
// HOW IT GETS ITS DATA (the important part)
//   Homepage's own customapi widget has already fetched the JSON from gpu_status.py and drawn one value box:
//       <div class="service-block"><div class="service-block-label">GPU</div><div class="service-block-value">NAME|load|...</div></div>
//   This script only READS those two elements (label "GPU", value = one packed text, see gpu_status.py pack()) and draws the card next to
//   them. It never fetches anything itself: no second request, no CORS, no keys in the browser.
//
// HOW IT REDRAWS
//   Homepage (React) rewrites the value text after every refresh. A MutationObserver (bottom of this file) calls apply() again.
//   Two guards stop it from looping on its own edits: our elements carry the class "hx-own" (the observer ignores them) and
//   draw() compares a signature of the numbers (data-sig) and does nothing if they did not change.
(function () {
  'use strict';

  var LABEL = /^gpu$/i;                         // the `label:` of the widget mapping in services.yaml (exact word, any case)
  var LIMITS = { gpu: [75, 83], vram: [95, 105] };   // degrees C: [warm from, too hot from]. Same numbers as our real card; change to taste.

  // ---------- small helpers ----------
  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function setAttr(e, k, v) { if (e.getAttribute(k) !== v) e.setAttribute(k, v); }   // write only when changed: fewer observer wake-ups
  function gb(mb) { return (mb / 1024).toFixed(1) + ' GB'; }
  function num(v, unit) { return v == null ? 'n/a' : v + unit; }
  function level(kind, t) { return t == null ? 'none' : t >= LIMITS[kind][1] ? 'crit' : t >= LIMITS[kind][0] ? 'warn' : 'ok'; }

  // ---------- 1. read the packed value ----------
  // order: name|load|used MiB|total MiB|temp|vram temp|power|power limit|fan|core MHz|memory MHz|encoder|decoder|pstate|driver|app:MiB;app:MiB
  function parse(text) {
    var p = text.split('|');
    if (p.length < 15) return null;             // not our value: do nothing
    function n(i) { var x = parseFloat(p[i]); return isNaN(x) ? null : x; }
    var apps = (p[15] || '').split(';').filter(Boolean).map(function (s) {
      var i = s.lastIndexOf(':'); return { name: s.slice(0, i), mb: parseFloat(s.slice(i + 1)) || 0 };
    });
    return { name: p[0], load: n(1), used: n(2), total: n(3), temp: n(4), vtemp: n(5), power: n(6), plimit: n(7), fan: n(8),
             sm: n(9), mem: n(10), enc: n(11), dec: n(12), pstate: p[13] || null, driver: p[14] || null, apps: apps };
  }

  // overall health from the two temperatures: 'ok' | 'warn' | 'crit'
  function health(d) {
    var probs = [], lv = 'ok';
    [['gpu', d.temp, 'GPU core'], ['vram', d.vtemp, 'GPU memory']].forEach(function (x) {
      var l = level(x[0], x[1]);
      if (l === 'crit') { lv = 'crit'; probs.push(x[2] + ' too hot'); } else if (l === 'warn') { if (lv === 'ok') lv = 'warn'; probs.push(x[2] + ' warm'); }
    });
    return { level: lv, text: lv === 'ok' ? 'GPU OK' : lv === 'crit' ? 'GPU too hot' : 'GPU warm', problems: probs };
  }

  // ---------- 2. the hover popup (one shared box, filled from the JSON in data-hx-gpu of the element under the mouse) ----------
  var tip = null, tipFor = null;
  function line(box, k, val, cls) {
    var r = el('div', 'hx-gtip-line' + (cls ? ' ' + cls : ''));
    r.appendChild(el('span', 'hx-gtip-k', k)); r.appendChild(el('span', 'hx-gtip-v', val)); box.appendChild(r);
  }
  function tipBuild(d) {
    var box = el('div', 'hx-gtip-box'), head = el('div', 'hx-gtip-head'), h = health(d);
    function temp(k, kind, v) { var l = level(kind, v); line(box, k, num(v, ' °C') + (l === 'warn' ? ', warm' : l === 'crit' ? ', too hot' : ''), l === 'crit' ? 'bad' : ''); }
    head.appendChild(el('span', 'hx-gtip-title', d.name));
    head.appendChild(el('span', 'hx-gtip-badge ' + (h.level === 'ok' ? 'up' : h.level === 'crit' ? 'hot' : 'warm'), h.level === 'ok' ? 'HEALTHY' : h.level === 'crit' ? 'PROBLEM' : 'WARNING'));
    box.appendChild(head);
    if (h.problems.length) line(box, 'Attention', h.problems.join(', '), h.level === 'crit' ? 'bad' : '');
    temp('GPU core', 'gpu', d.temp);
    temp('GPU memory', 'vram', d.vtemp);
    line(box, 'Power', d.power == null ? 'n/a' : Math.round(d.power) + ' W' + (d.plimit ? ' of ' + Math.round(d.plimit) + ' W' : ''));
    line(box, 'GPU card fan', num(d.fan, ' %'));
    line(box, 'Core clock', num(d.sm, ' MHz'));
    line(box, 'Memory clock', num(d.mem, ' MHz'));
    line(box, 'Performance state', d.pstate || 'n/a');
    line(box, 'Encoder / decoder', num(d.enc, ' %') + ' / ' + num(d.dec, ' %'));
    line(box, 'Video memory', d.used == null ? 'n/a' : gb(d.used) + ' of ' + gb(d.total));
    if (d.apps.length) {
      box.appendChild(el('div', 'hx-gtip-sub', 'Using the GPU'));
      d.apps.forEach(function (a) { line(box, a.name, gb(a.mb)); });
    }
    if (d.driver) box.appendChild(el('div', 'hx-gtip-foot', 'Driver ' + d.driver));
    return box;
  }
  function showTip(target) {
    if (tipFor === target) return;
    var d; try { d = JSON.parse(target.getAttribute('data-hx-gpu')); } catch (e) { return; }
    if (!tip) { tip = el('div', 'hx-gtip hx-own'); document.body.appendChild(tip); }
    tip.textContent = ''; tip.appendChild(tipBuild(d)); tipFor = target;
    var r = target.getBoundingClientRect(), w = tip.offsetWidth, h = tip.offsetHeight;
    var top = r.bottom + 8; if (top + h > window.innerHeight - 8) top = Math.max(8, r.top - h - 8);   // flip above if no room below
    tip.style.left = Math.max(8, Math.min(window.innerWidth - w - 8, r.left + r.width / 2 - w / 2)) + 'px';
    tip.style.top = top + 'px';
    tip.classList.add('on');
  }
  function hideTip() { if (tip) tip.classList.remove('on'); tipFor = null; }
  document.addEventListener('mouseover', function (e) {
    var t = e.target.closest ? e.target.closest('[data-hx-gpu]') : null;
    if (t) showTip(t); else hideTip();
  });
  window.addEventListener('scroll', hideTip, true);

  // ---------- 3. draw the card ----------
  function draw(b, v, d) {
    var box = b.querySelector('.hx-gpu');
    if (!box) { box = el('div', 'hx-gpu hx-own'); b.insertBefore(box, v); }    // our box sits before Homepage's (hidden) value
    var h = health(d), li = b.closest('li.service');
    if (li) setAttr(li, 'data-hx-level', h.level);                              // CSS paints a red outline on the tile when 'crit'
    var sig = JSON.stringify(d);
    if (box.getAttribute('data-sig') === sig) return;                           // nothing changed: do not touch the DOM
    box.setAttribute('data-sig', sig);
    box.textContent = '';
    var tipData = JSON.stringify(d);
    function hover(e) { setAttr(e, 'data-hx-gpu', tipData); return e; }          // every part of the card opens the same popup

    var top = el('div', 'hx-gpu-top');                                           // health pill, top right of the tile
    top.appendChild(hover(el('span', 'hx-gpu-pill ' + h.level, h.text)));
    box.appendChild(top);

    var rows = el('div', 'hx-gpu-rows');                                         // three bars: [label, value, max, text, extra class]
    [['GPU load', d.load, 100, num(d.load, '%'), ''],
     ['GPU memory', d.used, d.total, d.used == null ? 'n/a' : gb(d.used), 'mem'],
     ['Power', d.power, d.plimit, d.power == null ? 'n/a' : Math.round(d.power) + ' W', '']].forEach(function (x) {
      var row = el('div', 'hx-gpu-row' + (x[4] ? ' ' + x[4] : ''));
      row.appendChild(el('b', '', x[0]));
      var bar = el('span', 'hx-gpu-bar'), fill = el('i');
      fill.style.width = (x[1] == null || !x[2] ? 0 : Math.min(100, Math.round(100 * x[1] / x[2]))) + '%';
      bar.appendChild(fill); row.appendChild(bar);
      row.appendChild(el('em', '', x[3]));
      rows.appendChild(row);
    });
    box.appendChild(hover(rows));

    var chips = el('div', 'hx-gpu-chips');                                       // temperature chips coloured by the limits, then video engines
    [['GPU', level('gpu', d.temp), d.temp == null ? 'n/a' : Math.round(d.temp) + '°'],
     ['VRAM', level('vram', d.vtemp), d.vtemp == null ? 'n/a' : Math.round(d.vtemp) + '°'],
     ['NVENC', d.enc == null ? 'none' : 'use', d.enc == null ? 'n/a' : Math.round(d.enc) + '%'],
     ['NVDEC', d.dec == null ? 'none' : 'use', d.dec == null ? 'n/a' : Math.round(d.dec) + '%'],
     ['State', 'none', d.pstate || 'n/a']].forEach(function (x) {
      var c = el('span', 'hx-gpu-chip ' + x[1], x[0] + ' ');
      c.appendChild(el('b', '', x[2])); chips.appendChild(c);
    });
    box.appendChild(hover(chips));

    var cells = el('div', 'hx-gpu-cells');                                       // three equal cells: icon + figure, name underneath
    [['fan', 'GPU fan', d.fan == null ? 'n/a' : Math.round(d.fan) + '%', false],
     ['core', 'Core', d.sm == null ? 'n/a' : String(Math.round(d.sm)), true],
     ['mem', 'Memory', d.mem == null ? 'n/a' : String(Math.round(d.mem)), true]].forEach(function (x) {
      var s = el('span', 'hx-gpu-cell ' + x[0] + (x[3] && /^\d+$/.test(x[2]) ? ' mhz' : ''));   // class mhz adds the " MHz" unit in CSS
      s.appendChild(el('i', 'hx-gpu-ico')); s.appendChild(el('i', 'hx-gpu-w', x[1] + ' ')); s.appendChild(el('b', '', x[2]));
      cells.appendChild(s);
    });
    box.appendChild(hover(cells));

    var foot = el('div', 'hx-gpu-foot');
    foot.appendChild(el('span', '', d.name));
    box.appendChild(hover(foot));
  }

  // ---------- 4. the loop: look at every value box Homepage drew ----------
  function apply() {
    document.querySelectorAll('.service-block').forEach(function (b) {
      var v = b.querySelector('.service-block-value'), l = b.querySelector('.service-block-label');
      if (!v || !l || !LABEL.test(l.textContent.trim())) return;               // the label is the hook
      var d = parse(v.textContent.trim()); if (!d) return;                     // wrong value shape: do nothing
      b.classList.add('hx-gpu-host');                                           // CSS hides Homepage's own label and value in this box
      draw(b, v, d);
    });
  }
  var queued = false;
  new MutationObserver(function (records) {
    for (var i = 0; i < records.length; i++) {
      var t = records[i].target, node = t.nodeType === 1 ? t : t.parentElement;
      if (node && node.closest && node.closest('.hx-own')) continue;            // our own edit: ignore
      if (!queued) { queued = true; requestAnimationFrame(function () { queued = false; apply(); }); }
      return;
    }
  }).observe(document.documentElement, { childList: true, subtree: true, characterData: true });
  apply();
})();
