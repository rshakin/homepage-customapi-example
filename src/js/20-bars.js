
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
