# AGENTS.md - instructions for AI coding agents (ChatGPT, Codex and others)

## What this repo is
A worked example of turning Homepage (gethomepage) `customapi` widgets into custom visuals: a status service serves JSON, Homepage fetches it, `custom.js` reads the value boxes Homepage already drew and restyles them, `custom.css` colours them. All data in the repo is invented.

## Layout
- `fake-status/fake-status.py` (+ `.service`): stdlib-only demo status service, `GET /status`.
- `config/`: what Homepage mounts: `services.yaml`, `settings.yaml`, and the BUILT `custom.js` / `custom.css`.
- `src/js/NN-*.js`, `src/css/NN-*.css`, `build.py`: the sources. Never edit `config/custom.js` or `config/custom.css` by hand; edit `src/` and run `python3 build.py`.
- All JS fragments form ONE closure: `00-core.js` opens it, `90-tail.js` closes it. A fragment alone is not valid JS.
- `services/<name>/` + `docs/endpoints/`: generic read-only status services per endpoint type (index: `docs/endpoints/README.md`). Check that index for an existing example before writing a new one; mark a new example "tested" only if you ran its test against a mock or a real API.
- `README.md` explains how it works; `docs/AI-PROMPTS.md` has ready prompts.

## Rules
- No secrets in the repo: no tokens, API keys, passwords, real hostnames, real IPs, domains or personal names. Examples stay invented (`my-status`, `192.0.2.x`-style documentation addresses, `example.com`).
- Tokens a status service needs are read from environment variables by NAME (never written to files in the repo) and must be read-only credentials with the smallest scope.
- Status services are LAN-only: bind to 127.0.0.1 or the container network, never expose them to the internet, and never add write or control endpoints to a status service.
- custom.js must not fetch anything. It only reads what Homepage already rendered (`.service-block`, `.service-block-label`, `.service-block-value`).
- Keep the two loop guards: our elements carry class `hx-own` (ignored by the MutationObserver) and attributes/styles are written only when the value changed.
- Our CSS classes start with `hx-`. Do not restyle Homepage's own classes globally.
- Do not commit or push unless the user asks. If you cannot run commands, give the user exact commands to run and ask for the output.

## Ask the user first
1. Which Homepage version, and how is it installed (Docker/compose, npm/pnpm from source, Kubernetes)? Where is the `config` folder?
2. Which service or data source is the new card for, and what does its API return (a sample JSON with invented or masked values)?
3. How does the service run (container, systemd, another host), and which address can the Homepage server reach it on?
4. Is a token needed? Is a read-only one available? Where is it stored (environment variable name only, never the value)?
5. What should the card show (numbers, bars, squares, a popup) and which colours or thresholds?

## Add a new card, step by step
1. Get a sample of the JSON (`curl -s URL`). Decide the flat fields. A list can be packed into one text field such as `U,name,36;W,name2,57`.
2. Add a `customapi` widget in `config/services.yaml` with `url`, `refreshInterval` and `mappings` (`field`, `label`, `format`, optional `suffix`). The `label` is the hook.
3. If a status service is needed, write it read-only, LAN-bound, with a `/health` route; add a systemd unit or compose service.
4. Add `src/js/NN-name.js` using `registerBlock(function (c) { if (!/^label$/i.test(c.label)) return; ... })`. `c.text` is the value, `c.b` the box, `c.v` the value element. Check the value shape with a regex before drawing; do nothing if it does not match.
5. Add `src/css/NN-name.css` with `hx-` classes and the colour variables.
6. `python3 build.py && node --check config/custom.js`.
7. Test: `docker compose up -d`, open the page, hard reload, F12 console clean, values redraw after the next refresh, popup works. Use invented data for anything shown or screenshotted.
8. Update the README only if behaviour changed.

## Build and test
```
python3 build.py
node --check config/custom.js
python3 -m py_compile fake-status/fake-status.py
docker compose up -d      # Homepage at http://localhost:3000, fake service inside the compose network
```
Troubleshooting table: README.md.
