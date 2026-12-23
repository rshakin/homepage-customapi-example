// custom.js is built from the pieces in src/js (see build.py). All pieces together form ONE closure: this file opens it, 90-tail.js closes it.
// What it does: Homepage has already fetched the JSON (customapi widget) and drawn one ".service-block" per mapping, each with a
// ".service-block-label" and a ".service-block-value". We only READ those two elements and restyle the block. No fetch of our own.
(function () {
  // registerBlock(fn): fn(c) is called for every value box on every apply(); c = { b: the box, v: value element, l: label element, text, label }
  var BLOCKS = [];
  function registerBlock(fn) { BLOCKS.push(fn); }

  // Writing an attribute or a style only when it really changes keeps our own edits from waking the MutationObserver again and again.
  function setAttr(el, k, v) { if (el.getAttribute(k) !== v) el.setAttribute(k, v); }
  function setVar(el, k, v) { if (el.style.getPropertyValue(k) !== v) el.style.setProperty(k, v); }

  // One shared hover popup. Anything with data-tip (a JSON string) opens it; the "own" class marks our elements so the observer ignores them.
  var tip = null;
  function showTip(target, build) {
    if (!tip) { tip = document.createElement('div'); tip.className = 'hx-tip hx-own'; document.body.appendChild(tip); }
    tip.textContent = ''; tip.appendChild(build(JSON.parse(target.getAttribute('data-tip'))));
    var r = target.getBoundingClientRect();
    tip.style.display = 'block';
    tip.style.left = Math.max(8, Math.min(window.innerWidth - tip.offsetWidth - 8, r.left + r.width / 2 - tip.offsetWidth / 2)) + 'px';
    tip.style.top = (r.bottom + 8 + window.scrollY) + 'px';
  }
  function hideTip() { if (tip) tip.style.display = 'none'; }
  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }

  // The loop: look at every value box Homepage drew and hand it to the registered handlers.
  function apply() {
    document.querySelectorAll('.service-block').forEach(function (b) {
      var v = b.querySelector('.service-block-value'), l = b.querySelector('.service-block-label');
      if (!v || !l) return;
      var c = { b: b, v: v, l: l, text: v.textContent.trim(), label: l.textContent.trim() };
      BLOCKS.forEach(function (fn) { fn(c); });
    });
  }

  // ----- "Drives" box: the text "U,nvme0,36,500,3100;W,sdb,57,8000,20100" becomes a row of coloured squares with a hover popup -----
  // fields per drive: state (U ok, W warm, D down), name, temperature C, size GB, power-on hours
  var DRIVES = /^[UWD],[^;]*(;[UWD],[^;]*)*$/;
  registerBlock(function (c) {
    if (!/^drives$/i.test(c.label) || !DRIVES.test(c.text)) return;
    var box = c.b.querySelector('.hx-drives');
    if (!box) { box = el('div', 'hx-drives hx-own'); c.b.appendChild(box); c.b.classList.add('hx-has-drives'); }
    if (box.getAttribute('data-sig') === c.text) return;          // nothing new since the last refresh: leave the squares alone
    box.setAttribute('data-sig', c.text); box.textContent = '';
    c.text.split(';').forEach(function (e) {
      var f = e.split(','), d = { s: f[0], name: f[1], temp: +f[2], size: +f[3], hours: +f[4] };
      var sq = el('div', 'hx-drive hx-' + (d.s === 'U' ? 'ok' : d.s === 'W' ? 'warn' : 'down'), d.s === 'D' ? '–' : String(d.temp));
      sq.setAttribute('data-tip', JSON.stringify(d)); box.appendChild(sq);
    });
  });
  function driveTip(d) {
    var w = el('div', 'hx-tipbox');
    w.appendChild(el('b', null, d.name)); w.appendChild(el('span', 'hx-st hx-' + (d.s === 'U' ? 'ok' : d.s === 'W' ? 'warn' : 'down'), d.s === 'U' ? 'healthy' : d.s === 'W' ? 'warm' : 'offline'));
    [['Temperature', d.s === 'D' ? '-' : d.temp + ' °C'], ['Size', d.size >= 1000 ? d.size / 1000 + ' TB' : d.size + ' GB'], ['Power on', d.hours > 0 ? Math.round(d.hours / 24) + ' days' : null]].forEach(function (r) {
      if (r[1] === null) return;                       // no power-on hours (0 or -1 in the data): leave the row out
      var row = el('div', 'hx-row'); row.appendChild(el('span', null, r[0])); row.appendChild(el('span', null, r[1])); w.appendChild(row);
    });
    var bar = el('div', 'hx-bar'), fill = el('i'); fill.style.width = Math.min(100, Math.max(0, d.temp)) + '%'; bar.appendChild(fill); w.appendChild(bar);
    return w;
  }
  document.addEventListener('mouseover', function (e) { var t = e.target.closest && e.target.closest('.hx-drive'); if (t) showTip(t, driveTip); });
  document.addEventListener('mouseout', function (e) { if (e.target.closest && e.target.closest('.hx-drive')) hideTip(); });

  // ----- CPU / Mem / Temp boxes: a thin bar under the number and a colour level -----
  registerBlock(function (c) {
    var m = /^(cpu|mem|temp)$/i.exec(c.label); if (!m) return;
    var n = parseFloat(c.text); if (isNaN(n)) return;
    var temp = /^temp$/i.test(m[1]);
    var level = temp ? (n >= 60 ? 'crit' : n >= 50 ? 'warn' : 'ok') : (n >= 90 ? 'crit' : n >= 75 ? 'warn' : 'ok');
    c.b.classList.add('hx-meter');
    setAttr(c.b, 'data-level', level);
    setVar(c.b, '--hx-pct', Math.min(100, Math.max(0, n)) + '%');   // a temperature in C maps straight onto the bar (0-100 C)
  });

  // Homepage (React) re-renders the value boxes after every refresh. Watch the page and redraw, but ignore changes we made ourselves (class "hx-own"),
  // otherwise our own squares would trigger the observer forever. requestAnimationFrame batches a burst of changes into one apply().
  var queued = false;
  new MutationObserver(function (records) {
    for (var i = 0; i < records.length; i++) {
      var t = records[i].target, node = t.nodeType === 1 ? t : t.parentElement;
      if (node && node.closest && node.closest('.hx-own')) continue;
      if (!queued) { queued = true; requestAnimationFrame(function () { queued = false; apply(); }); }
      return;
    }
  }).observe(document.documentElement, { childList: true, subtree: true, characterData: true });
  apply();
})();
