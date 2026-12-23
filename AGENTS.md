# AGENTS.md - the one instruction file for AI agents (Claude Code, ChatGPT, Codex, any other)

Follow this file and you can build a working Homepage card for a new service end to end. `CLAUDE.md` only adds Claude-specific tips; `docs/AI-PROMPTS.md` has three short prompts for humans. Human-facing explanation and the troubleshooting table are in `README.md`.

## 1. Purpose and data flow
This repo shows how to turn a [Homepage](https://gethomepage.dev) `customapi` widget into a custom visual card, with invented data only.
```
status service  ->  flat JSON  ->  customapi widget  ->  custom.js reads the rendered value  ->  custom.css styles it
(your code,         (/status)      (Homepage's server    (the .service-block elements         (hx- classes,
 read-only)                         fetches it)           Homepage already drew; no fetch)     colour variables)
```
1. A small **status service** runs all the time as a systemd service: a background loop calls the real system's API (GET only, read-only credential) every few seconds, tidies the answer, keeps the latest copy in memory and serves it at once as one flat JSON document on a local port. A slow source therefore cannot freeze the card, and secrets stay in the service's env file, not in Homepage. If no good value exists it publishes null, never a fake number. The plain-language version for humans is in `README.md` ("How it works").
2. Homepage's `customapi` widget fetches that URL on its `refreshInterval` and prints one value box per mapping (`.service-block` with a `.service-block-label` and a `.service-block-value`).
3. **custom.js never fetches.** It finds the box by its label, reads the value text, draws bars/squares/popup, and redraws after Homepage rewrites the value (MutationObserver).
4. **custom.css** colours and lays it out. Values can be packed into one text field (`U,name,36;W,name2,57`): one widget field, any number of items.

## 2. Ask the user first (do not start before you have answers)
1. Which Homepage version, and how is it installed (Docker/compose, npm/pnpm from source, Kubernetes)?
2. Where is the Homepage `config` folder (the one with `services.yaml`)? Is `custom.js`/`custom.css` already in use there?
3. Which service or data source is the card for, and what does its API return (a sample JSON with values masked)?
4. How does that service run (container, systemd, other host), and which address can the Homepage SERVER (not the browser) reach it on?
5. Credentials plan: is a read-only token/user available or must one be created (steps in `docs/endpoints/<name>.md` if the service is listed)? Where will it live (environment variable NAME only, never the value in chat or files)?
6. Is there a throwaway Homepage (a test container) to try this on first? If not, offer the compose file in this repo; never begin on the live dashboard.
7. What should the card show (numbers, bars, squares, popup), and are there thresholds/colours they prefer?
If you cannot run commands yourself, give the user exact commands and ask for the output.

## 3. Layout
- `fake-status/` demo service; `config/` what Homepage mounts (`services.yaml`, `settings.yaml`, BUILT `custom.js`/`custom.css`); `docker-compose.yml` runs Homepage + the demo service.
- `src/js/NN-*.js`, `src/css/NN-*.css` + `build.py`: sources. **Edit `src/`, never the built files in `config/`; run `python3 build.py`.** Fragments are joined byte for byte in file-name order; JS fragments form ONE closure (`00-core.js` opens it with `registerBlock`/`apply`, `90-tail.js` closes it with the observer), so a fragment alone is not valid JS.
- `services/<name>/` generic status services (script, unit, `env.example`, widget snippet, example JSON, test) with `services/statuslib.py` as the shared server code; per-endpoint docs and the index: `docs/endpoints/README.md`. Check it for an existing example first.
- `examples/gpu-card/` a complete, self-contained single-file card (no build step), the reference for the style in section 8.

## 4. Recipe: a new card from zero
1. **Sample the data.** `curl -s <api>` with the read-only credential (from an environment variable, never typed into history). Decide the flat fields; pack lists into one text field with `,` inside an item and `;` between items. Names must not contain those characters.
2. **Status script** `services/<name>/<name>-status.py`: stdlib only, `from statuslib import clean, num, serve`, a `build()` that makes the API calls (GET only) and returns the flat dict, `serve(build, <port>)`. Missing values are `-1` or `null`, never a made-up number. Never print or log tokens or exception texts (class name only).
3. **systemd unit** (copy a sibling): `EnvironmentFile=-/etc/<name>-status.env`, bound to `127.0.0.1`, `DynamicUser=yes` (or the minimum extra rights it really needs), `NoNewPrivileges`, `ProtectSystem=strict`. Install: copy the script and `statuslib.py` into `/opt/<name>-status/`.
4. **`env.example`** with the variable NAMES only (empty values). The real file is `/etc/<name>-status.env`, owner root, mode 600.
5. **Widget** in `config/services.yaml`: `type: customapi`, `url`, `refreshInterval`, `mappings` (`field`, `label`, `format: text|number|float`, optional `suffix`). The `label` is the hook. Put a packed list in its own widget so it gets a full-width row.
6. **JS block** `src/js/NN-name.js`: `registerBlock(function (c) { if (!/^label$/i.test(c.label)) return; ... })`. `c.text` is the value, `c.b` the box. Check the value with a regex first and do nothing if it does not match. Use the existing helpers `el`, `setAttr`, `setVar`, `showTip`. Keep BOTH loop guards: elements you add carry class `hx-own` (the observer ignores them) and attributes/styles are written only when the value changed (compare a `data-sig` copy of the text).
7. **CSS** `src/css/NN-name.css`: classes starting with `hx-`, colours from the variables in `00-base.css`; later files win, so an override goes in a higher number. Number fragments with gaps (10, 20, 30) so you can insert later.
8. **Build and check:** `python3 build.py && node --check config/custom.js && python3 -m py_compile services/<name>/<name>-status.py`.
9. **Test** the script without the real system (section 9), then run the example Homepage: `docker compose up -d`.
10. **Deploy to a live Homepage (only after the user says go):** (a) copy the new files to a staging folder and `diff -u` against the live `config/`; show the user the diff (dry run). (b) back up the live files: `cp -p custom.js custom.js.bak-$(date +%Y%m%d-%H%M%S)`, same for `custom.css` and `services.yaml`. (c) install the files; Homepage re-reads `services.yaml` by itself in most installs (restart the container if the tile does not appear), the browser needs a hard reload for JS/CSS. (d) **Rollback:** copy the `.bak-*` files back and hard reload; stop the status service with `systemctl disable --now <name>-status`.
11. Update `docs/endpoints/` only if you added a reusable endpoint example; mark it "tested" only if you ran its test against a mock or a real API, otherwise "untested sketch" with the reason.

## 5. Verification checklist (in this order)
1. `curl -s http://127.0.0.1:<port>/status` shows the JSON you expect; `/health` answers.
2. From the Homepage server/container the same URL works (`docker compose exec homepage wget -qO- http://<service>:<port>/status`).
3. **Plain text card first:** with no custom.js change the tile shows the raw values. If this fails, fix the widget/service before any styling.
4. Then the styled card: squares/bars appear, colours match the thresholds, the popup opens.
5. Browser console (F12) has no red errors; Network shows `custom.js` and `custom.css` loading with 200.
6. The card redraws after the next refresh interval (watch a value change) and the page stays responsive (no observer loop, CPU idle).
7. Edge cases: stop the service (card must show "-"/n/a, not zeros or old numbers as if live), a missing field, an empty list.
8. Screenshot with invented or fixture data, compare with the intent; no real names, hosts or addresses in it.

## 6. Failure causes and fixes
Detailed table with commands: `README.md` ("Troubleshooting"). Short version:
- Nothing restyled: the label in the JS does not match the widget `label:` exactly (compare with the text on the page, not the YAML you remember).
- Class names changed between Homepage versions: re-read `.service-block`, `.service-block-label`, `.service-block-value` in the inspector and adjust `apply()` in `00-core.js` only.
- Old behaviour after an edit: browser cache (hard reload); the built `config/custom.js` was not rebuilt.
- Frozen page: observer loop; the guards in recipe step 6 were removed.
- Mixed content behind an https reverse proxy: only things the browser itself loads matter; the widget `url:` is fetched by the Homepage server.
- **Values of -1, 0 or null: show "n/a" or "-", never a fake number.** In the JS treat negative/non-numeric as missing. In the service keep the last good value for a short time (minutes), then report null. The TrueNAS lesson: a "now" reporting window ends with an all-zero row, so the API's own average dropped out on about every other refresh and the tile showed -1 C; the fix averages the real samples itself, ignores zero/null rows and keeps the last good value for 5 minutes (`services/truenas/`, `docs/endpoints/truenas.md`).
- 401/403 from an API: stop calling for a while (a wrong key can trigger login protection or a token revocation); do not loop.

## 7. Safety rules
- Read-only credentials with the smallest rights. Secrets exist only as environment variable NAMES in the repo; real values live in a root-only env file. Never print, log, echo, commit or paste a token; if one is shown by accident, stop and tell the user.
- Status services bind to `127.0.0.1` or a private container network, serve GET only, and never expose control/write endpoints. Never expose them to the internet. Prefer a read-only proxy over a raw Docker socket.
- No deploy to a live Homepage without a dry-run diff and a timestamped backup (recipe step 10). No restarts, deletes or permission changes without the user's go.
- Examples and screenshots use invented data: no real IPs (use `192.0.2.x`, `198.51.100.x`, `203.0.113.x`), hostnames (`*.example.lan`), tokens, names or layout of the user's setup.
- Do not commit or push unless the user asks. Commit authors must stay the user's configured noreply identity; never write a real name or host into files or messages.

## 8. Style guide (taken from `examples/gpu-card`)
- Colours (CSS variables): text `#e8eef7`, muted `#8f9fb8`, accent blue `#7fdcff`, violet `#c89bff`, ok `#3ddc84`, warn `#ff9a3d`, crit `#ff5c5c`, hairlines `rgba(255,255,255,.08)`, bar track `rgba(255,255,255,.12)`. Define them once in `:root`, use only the variables in rules.
- Thresholds as `[warn from, crit from]` pairs in one constant at the top of the JS; GPU core 75/83 C, VRAM 95/105 C. State words: healthy, warm, too hot. One level function used by bars, chips and the popup.
- Spacing: bars 7 px high with 4 px radius, rows are a grid `92px 1fr 54px` with 8 px gap, chips 10.5 px text with 2-4 px padding and 5 px radius, cells in a 3-column grid with 5 px gap, tile text 12 px (title 14 px/600).
- Missing values: "n/a" in muted colour; units muted and smaller than the figure; tabular numerals for numbers that change.
- One popup for the whole card (data in a `data-` attribute, shared tip element, hover on every part); popup content repeats every figure plus details, nothing that is not in the data.
- Our CSS classes start with `hx-`; never restyle Homepage's own classes globally; scope tile changes with `li.service:has(.hx-yourcard)`.

## 9. Testing without real hardware
- Every status service takes its data from one function (`build()`); tests replace the system with a mock: a local HTTP server (`services/proxmox/test_proxmox.py`, `services/pfsense/test_pfsense.py`), a unix-socket server (`services/docker/test_docker.py`), a fake command script on `PATH`/env (`services/smartctl/test_smartctl.py`), or plain fixtures (`services/truenas/test_cputemp.py`). Run: `python3 services/<name>/test_*.py`.
- `examples/gpu-card` has a sample mode: `GPU_SMI_FIXTURE` / `GPU_APPS_FIXTURE` point at saved readings (`fixtures/`, one real idle reading, one invented hot one) and `docker-compose.demo.yml` runs the whole card without a GPU.
- `fake-status/fake-status.py` serves random invented values for trying a new block quickly.
- State in your report which parts were run against a mock and which were never run against the real system.
