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
