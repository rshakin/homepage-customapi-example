# CLAUDE.md

Read `AGENTS.md` first and follow it: it is the single, complete instruction file for this repo (data flow, questions to ask, step-by-step recipe, verification checklist, failure causes, safety rules, style guide, testing without hardware). Nothing from it is repeated here.

Claude Code tips:
- Start in plan mode for a new card: ask the questions in AGENTS.md section 2, then propose the file list (status script, unit, `env.example`, widget, `src/js` and `src/css` fragments) before writing anything.
- Use a sub-agent or a separate pass for the live check: reading the built `config/custom.js` after `python3 build.py`, and running every `services/*/test_*.py`.
- Run commands yourself (`python3 build.py`, `node --check config/custom.js`, the tests, `docker compose up -d` on a throwaway Homepage). Never read env files or print tokens; check a secret file's existence and mode with `ls -l` only.
- Use the browser tools only against the throwaway Homepage and only with invented or fixture data; close any browser you started.
- Do not commit or push unless asked.
