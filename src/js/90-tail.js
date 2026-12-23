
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
