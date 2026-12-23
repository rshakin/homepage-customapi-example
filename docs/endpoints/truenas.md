# TrueNAS (status: untested sketch for the API calls; cpu_temp() and drive rows tested with fixtures)

**Folder:** `services/truenas/` · **Port:** 8702 · **Test:** `python3 services/truenas/test_cputemp.py` (fixtures only).
Why not "tested": the API part needs a WebSocket server speaking TrueNAS' JSON-RPC and the third-party `websockets` package (`pip install websockets`; the only non-stdlib dependency in this set). No mock of that was written.

## API calls
JSON-RPC 2.0 over a WebSocket at `wss://<host>/api/current`: `auth.login_with_api_key`, then `system.info`, `pool.query`, `disk.query`, `disk.temperatures`, `alert.list`, `reporting.get_data` (graphs `cpu` and `cputemp`).
Docs: https://api.truenas.com/ (pick your release) and https://www.truenas.com/docs/ (search "API keys"). The old REST API `/api/v2.0` is deprecated and removed in recent releases. Method names such as `reporting.get_data` changed between releases: check the API docs for yours.

## Create a read-only user and key
1. **Credentials > Local Users > Add**: username `homepage`, no password login, no shell, no SMB access. Give it only the role **Readonly Admin** (Roles field). 
2. Create an API key for that user (**Credentials > Local Users**, open the user, API Keys; on some releases it is the user menu at the top right. The exact place varies by release: see the docs page "Managing API Keys"). The key is shown once.
3. Never use an admin's key. Roles make the key read-only: a query method works, a write method is refused.

## Gotchas
- **A key used over plain HTTP/ws is revoked by TrueNAS.** Use `wss://` only; self-signed certificate: `TRUENAS_VERIFY_TLS=0` for a lab, or install a trusted certificate.
- **CPU temperature window gotcha.** `reporting.get_data` with a window ending "now" returns a newest row that is all zeros (the second still being written). The API's `aggregations.mean` then drops the value on about every other refresh, so a tile showed -1 C or 0 C. Fix used in `cpu_temp()`: ignore rows that are zero, null or outside 1..125 C, average the real samples yourself, and **keep the last good value for 5 minutes**; after that return `None` so the tile shows "-" rather than a fake number. The unit test covers: zero row ignored, all-zero window keeps the last value, 5-minute expiry, absurd values.
- Pools in other states: `pool.query` `status` is `ONLINE`, `DEGRADED`...; the sketch shows the first pool only.
- `disk.temperatures` returns `{name: temp}`; drives without a temperature (spun down, USB) become state D.
- Keep one WebSocket per refresh (as the sketch does) or one long-lived connection; do not open one per widget.

## What the JS expects
`drives` = `state,name,temp_c,size_gb,0;...`. This is exactly what the stock **Drives** block (`src/js/10-drives.js`) draws as squares: the last field is power-on hours, which this API does not give, so it is `0` and the popup leaves that row out. Numbers (`cpu`, `cpu_temp`, `pool_used_pct`, `alerts`) can be labelled `CPU`, `Temp` and so on for the stock bar block. `cpu_temp` may be `null`: Homepage shows its empty value and the JS ignores non-numeric text.
