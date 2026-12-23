# Copy-paste prompts for AI helpers

Use these with Claude Code, ChatGPT, Codex or any agent that can read this repo (or paste `AGENTS.md` first). Replace the parts in `<angle brackets>`. Never paste real tokens, passwords or private addresses into a chat; use placeholders and keep the real values in your own environment.

## 1. Add a new card for a service
```
Read AGENTS.md and README.md in this repo first.
I want a new Homepage card for <service name>. My Homepage is version <x.y.z>, installed with <docker compose / npm / other>, config folder <path>.
The service answers at <http://my-service:PORT/path> and returns JSON like this (values are examples):
<paste a short sample, masked>
It runs as <container / systemd / other host>. <It needs a read-only token, named in the environment variable MY_SERVICE_TOKEN | No token needed>.
Show: <for example, a row of coloured squares per disk and a hover popup | one number with a bar>. Thresholds: <warn at X, critical at Y>.
Follow the steps in "Add a new card" in AGENTS.md: customapi widget in services.yaml, a fragment in src/js and src/css, build, check. Keep it read-only and LAN-only, no secrets in files, invented example data only. Ask me anything missing before you write code. Do not commit.
```

## 2. Debug a card that does not draw
```
Read AGENTS.md and the Troubleshooting table in README.md first.
My card "<card title>" shows <nothing restyled / raw text / API Error / a frozen page>.
Homepage version: <x.y.z>, install: <method>.
The widget in services.yaml (tokens removed):
<paste the widget block>
What `curl -s <status url>` returns (masked):
<paste>
The browser console (F12) shows: <paste errors or "nothing">.
The label on the page reads exactly: "<text>".
Go through the checks in order (label match, JSON fields, console errors, cache, observer guards, mixed content) and tell me which one fails and the smallest fix. Show the change as a diff to src/, then the build command. Do not commit.
```

## 3. Port the tiles to a different Homepage version
```
Read AGENTS.md and README.md ("Tested with") in this repo first.
This repo was tested on Homepage v2.11.0. I run <new version> installed with <method>.
Steps: (1) list what in custom.js depends on Homepage's markup (class names, label/value structure, the config folder and how custom.js/custom.css are loaded) and check each against the <new version> release notes or source; (2) tell me how to confirm the class names in the browser inspector on my page; (3) propose the smallest changes, only in src/js/00-core.js and the CSS if needed; (4) give me a short test list to run (build, node --check, load the page, hard reload, console clean, redraw after refresh, popup).
Do not change behaviour beyond what the new version requires. Ask me for the page's class names if you cannot check them yourself. Do not commit.
```
