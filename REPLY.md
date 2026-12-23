Sure, here's a minimal working example. The trick: Homepage already does the fetching, so custom.js never calls the API. It just reads the boxes Homepage drew and restyles them.

`services.yaml`: pack a list into one text field and give it a label:
```yaml
- type: customapi
  url: http://my-status:8700/status
  refreshInterval: 5000
  mappings:
    - { field: drives, label: Drives, format: text }   # "U,nvme0,36;W,sdb,57"
```
`custom.js`: find the box by label, draw into it, redraw on every refresh:
```js
function apply() {
  document.querySelectorAll('.service-block').forEach(function (b) {
    var v = b.querySelector('.service-block-value'), l = b.querySelector('.service-block-label');
    if (!v || !l || !/^drives$/i.test(l.textContent) || b.dataset.sig === v.textContent) return;
    b.dataset.sig = v.textContent; /* build squares from v.textContent.split(';') ... */
  });
}
new MutationObserver(function (r) {
  if (!r.every(function (x) { return (x.target.parentElement || x.target).closest('.my-own'); })) apply();
}).observe(document.documentElement, { childList: true, subtree: true, characterData: true });
apply();
```
Homepage re-renders the values on each refresh, so the observer redraws; the `.my-own` check and the "only write if changed" guard stop it from looping on its own edits. custom.css then hides the raw text and colours the squares. It lives in your config folder, so Homepage updates don't touch it.

I put the whole thing together (fake data service, compose file, CSS, hover popup, build script, README, screenshot) in a folder; happy to share it.
