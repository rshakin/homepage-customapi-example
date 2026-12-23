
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
