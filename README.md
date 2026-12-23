# Homepage example: a customapi widget turned into visuals with custom.js and custom.css

All data is invented, except that the GPU example (`examples/gpu-card/fixtures/real-*.csv`) uses a saved real idle reading from one graphics card with all identifiers replaced by placeholders (see `examples/gpu-card/README.md`). A tiny fake service serves drive temperatures and CPU/memory numbers; Homepage fetches them with its normal `customapi` widget; `custom.js` restyles what Homepage drew.  See "Tested with" below.

![result](screenshot.png)  (also `screenshot-no-popup.png`)

## How it works (in plain words)
```
source (an API or a command)
   -> status script (a tiny web server, run as a systemd service)
   -> JSON page  (http://127.0.0.1:8700/status)
   -> Homepage customapi widget (fetches the page)
   -> custom.js + custom.css (restyle what the widget drew)
   -> the card
```
**The status script** runs all the time. A loop in the background asks the source for fresh data every few seconds, tidies it (clear labels, rounded numbers, a list packed into one text field like `U,disk1,36;W,disk2,57`) and keeps the latest copy in memory. When Homepage asks, the script hands that copy back at once, so the card loads fast and a slow or sleeping source cannot freeze it.

**Why not let Homepage call the source directly?** Secrets stay in one place (the script's env file, not the Homepage config); Homepage gets simple, clean data instead of a huge raw answer; and when a source changes, you fix one script, not every widget.

**Safety nets** (the full rules are in [AGENTS.md](AGENTS.md), sections 4, 6 and 7):
- The last good value is kept for a while; if there is none, the card shows "n/a", never a fake number like -1 (the TrueNAS lesson: an all-zero newest row once made the temperature vanish).
- Read-only: GET requests only, with a read-only credential.
- Secrets come from a root-only env file loaded by systemd; only the variable names are in `env.example`.
- Errors are quiet: only the error class name is published, never a URL or key.
- The script listens on localhost or a private network, never the internet.

**Checking one** (replace the port with yours):
```
curl -s http://127.0.0.1:8700/status          # is the JSON right?
systemctl status fake-status                  # is it running?
journalctl -u fake-status -n 30               # what did it say?
```
If the JSON is right and the card is wrong, the problem is the widget `label:` or the CSS/JS, not the script: see Troubleshooting below.

## Files
| File | What it does |
|---|---|
| `fake-status/fake-status.py` | Python standard library only. `GET /status` returns flat JSON with wandering random values, `GET /health` returns ok. Port 8700. |
| `fake-status/fake-status.service` | systemd unit for it (install path `/opt/fake-status/`, listens on 127.0.0.1). |
| `docker-compose.yml` | Option 2: fake service + Homepage together, nothing else. |
| `config/services.yaml` | The tile: two `customapi` widgets pointing at the service. |
| `config/settings.yaml` | Minimal title/theme/layout. |
| `config/custom.js`, `config/custom.css` | What Homepage loads. GENERATED from `src/` by `build.py` (committed so it works without building). |
| `src/js/*.js`, `src/css/*.css`, `build.py` | The fragments (see below). |
| `AGENTS.md`, `CLAUDE.md`, `docs/AI-PROMPTS.md` | `AGENTS.md` is the complete instruction file for any AI agent; `CLAUDE.md` adds Claude Code tips; the prompts file has three copy-paste prompts. |
| `examples/gpu-card/` | A complete, self-contained GPU card (single custom.js, no build step) with its own README, fixtures and demo mode. |
| `services/<name>/`, `docs/endpoints/` | Generic status-service examples (Proxmox, TrueNAS, pfSense, smartctl, Docker; the GPU example is `examples/gpu-card`) with API notes, read-only token steps and gotchas. Index: [docs/endpoints/README.md](docs/endpoints/README.md). The shared server code is `services/statuslib.py`. |
| `LICENSE` | MIT. |

## Run it (3 commands)
```
cd homepage-example
docker compose up -d
# open http://localhost:3000   (change the host side of the port mapping if 3000 is taken)
```
Without Docker for the fake service: copy `fake-status/` to `/opt/fake-status/`, install the unit, `systemctl enable --now fake-status`, and set the widget URL to `http://127.0.0.1:8700/status`.

## How the JS gets its data (the important part)
1. **Homepage does the fetching.** The `customapi` widget calls your URL on its `refreshInterval`, maps JSON fields to value boxes, and draws each box as `.service-block` containing `.service-block-label` (your `label:`) and `.service-block-value` (the formatted value).
2. **custom.js never fetches.** It reads those two elements from the DOM. So there is no second request, no CORS, no key in the browser; whatever Homepage can reach, the script can use.
3. **Hook = the label.** A handler checks the label text (`Drives`, `CPU`, `Mem`, `Temp`) and the value's shape (a regex). Several values can be packed into ONE text field, like `U,nvme0,36,500,3100;W,sdb,57,...`: one widget field, any number of squares.
4. **Drawing.** The Drives handler adds a sibling `div` with one coloured square per drive; CSS hides the raw text. The popup is one shared `div`, filled from a `data-tip` JSON attribute on the square under the mouse (event delegation on `document`). CPU/Mem/Temp get a CSS variable (`--hx-pct`) for a thin bar and a `data-level` attribute for the colour; the colours live in the CSS.
5. **Redraw after each refresh.** Homepage is a React app: on every refresh it rewrites the value text. A `MutationObserver` on the page calls `apply()` again (batched with `requestAnimationFrame`). Two rules keep it from looping: our own elements carry the class `hx-own` and the observer ignores changes inside them, and we write attributes or styles only when the value actually changed (`setAttr`, `setVar`; the drive row also compares a `data-sig` copy of the text).

## Add a second tile
Full recipe (status service, unit, widget, JS block, CSS, build, deploy and rollback): [AGENTS.md](AGENTS.md), section 4. In short: add a widget with a `label:`, a fragment `src/js/30-name.js` that calls `registerBlock(...)` for that label, run `python3 build.py`, hard reload.

## The fragment and build idea
- Keep one small file per widget in `src/js` and `src/css`; the number in the file name is the order.
- `build.py` joins them byte for byte into `config/custom.js` and `config/custom.css`. Nothing is added.
- All JS fragments form ONE closure: `00-core.js` opens it (helpers, `registerBlock`, `apply`), `90-tail.js` closes it (observer). A fragment alone is not valid JS.
- Edit fragments, never the built files. Many people can work on separate widgets without touching each other's files.

## Why it survives Homepage updates
Everything lives in your `config/` folder, which Homepage never overwrites, and the Homepage image itself is not patched. The script depends only on three public things: the `.service-block` / `-label` / `-value` class names and the text Homepage prints. Every handler checks that its label and value shape match and quietly does nothing if not, so a markup change breaks one visual, not the dashboard. Our classes start with `hx-` so they cannot clash. After an update, look at the page once; if a class name was renamed, change it in `00-core.js` only.

## Tested with
- Homepage **v2.11.0** (gethomepage, build shown in the page footer), run as a Docker container from `ghcr.io/gethomepage/homepage:latest` with the compose file in this repo (the `latest` tag on 2026-12-22). A real Homepage install on another version or install method (npm/pnpm from source, Kubernetes) was not tested.
- Browser: Chromium-based Chrome, desktop width. Firefox and Safari were not tried.
- To reproduce exactly, pin the image in `docker-compose.yml`, e.g. `ghcr.io/gethomepage/homepage:v2.11.0` (check that the tag exists on the registry).
- **Warning: class names can change between Homepage versions.** The script depends on `.service-block`, `.service-block-label` and `.service-block-value`. To re-check after an update: open the dashboard, press F12, click the element picker, click one value on a widget tile and read the class names on the box and on its label and value. If they differ, change the selectors in `src/js/00-core.js` (the `apply()` function) and rebuild. In the console, `document.querySelectorAll('.service-block').length` should be greater than 0.

## Troubleshooting
| Symptom | Check |
|---|---|
| Nothing is restyled | The `label:` in `services.yaml` must match the label tested in the JS exactly (the example tests `^drives$`, case-insensitive; spaces and wording count). Look at the label text on the page, not in the YAML you think you wrote. |
| The tile shows "API Error" or empty values | Run the status URL yourself from the machine running Homepage: `curl -s http://my-status:8700/status` (in Docker, from inside the container: `docker compose exec homepage wget -qO- http://my-status:8700/status`). The JSON must be flat and contain the `field:` names. |
| Still nothing | Press F12, Console tab: a red error from `custom.js` stops the whole script (for example a fragment that was not rebuilt, or a syntax error: run `node --check config/custom.js`). |
| Old behaviour after an edit | `custom.js` and `custom.css` are cached: hard reload (Ctrl/Cmd+Shift+R) or tick "Disable cache" in the Network tab. Check in the Network tab that `custom.js` and `custom.css` load with status 200. Both must be in the mounted `config` folder. |
| The page freezes or the CPU is at 100% | The MutationObserver is looping on its own edits. Keep the two guards: our elements carry the class `hx-own` and are ignored by the observer, and attributes or styles are written only when the value changed (`setAttr`, `setVar`, the `data-sig` check). |
| Works over http but not behind a reverse proxy | Mixed content: if the dashboard is served over https, every URL the page loads must be https too; the browser blocks http. Homepage's `url:` for widgets is fetched by the Homepage server, not the browser, so it may stay http inside your network; only things the JS itself would load (images, fonts) matter. Also set `HOMEPAGE_ALLOWED_HOSTS` to the name you use. |
| "CORS error" worries | Not applicable: the JS never calls your API. It reads the elements Homepage already drew from the data its server fetched. If you see a CORS error, some other code is fetching directly. |

## Notes
- `HOMEPAGE_ALLOWED_HOSTS: "*"` in the compose file is for a local demo only; list your real host names otherwise.
- The fake service binds to all interfaces only inside the compose network; the systemd unit binds to 127.0.0.1.
