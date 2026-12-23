# Copy-paste prompts for AI helpers

Point your agent at this repo first (Claude Code, ChatGPT/Codex or any other); it must read `AGENTS.md`, which holds the whole procedure. Replace the parts in `<angle brackets>`. Never paste real tokens or passwords into a chat; use placeholders.

## 1. Add a new card for a service
```
Read AGENTS.md in this repo and follow it. Add a Homepage card for <service>. Homepage <version>, installed with <method>, config folder <path>.
The service answers at <http://my-service:PORT/path> with JSON like (masked): <sample>. It runs as <container/systemd>. Credentials: <read-only token in env var MY_TOKEN | none>.
Show <what>, thresholds <warn/crit>. Ask me anything AGENTS.md says to ask first. Do not commit.
```

## 2. Debug a card that does not draw
```
Read AGENTS.md (sections 5 and 6) and the README troubleshooting table. My card "<title>" shows <symptom>. Homepage <version>, install <method>.
Widget block (tokens removed): <paste>. `curl -s <status url>` returns (masked): <paste>. Browser console: <paste or "nothing">. Label on the page: "<text>".
Check in the order of the checklist, name the one that fails, and give the smallest fix as a diff to src/. Do not commit.
```

## 3. Port the tiles to a different Homepage version
```
Read AGENTS.md and README ("Tested with"). Tested on Homepage v2.11.0; I run <version> via <method>.
List what in custom.js depends on Homepage's markup and config-folder behaviour, tell me how to confirm the class names in the inspector, propose the smallest change (only src/js/00-core.js and CSS if needed) and a test list. Do not commit.
```
