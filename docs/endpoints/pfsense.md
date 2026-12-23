# pfSense (status: tested against a mock)

**Folder:** `services/pfsense/` · **Port:** 8703 · **Test:** `python3 services/pfsense/test_pfsense.py` (mock shaped like the answers our own production script reads; field names such as `cpu_usage`, `temp_c`, `status`, `delay`, `loss`, `stddev`, `monitorip` come from that use, not from a fresh read of the package docs).

## IMPORTANT: the REST package is ending
pfSense has no official read API in CE. This example uses the community package **pfSense REST API (pfrest)**, https://pfrest.org/ and https://github.com/pfrest/pfSense-pkg-RESTAPI. Its README says the project will soon end and users should move to the official pfSense API; see the announcement https://github.com/pfrest/pfSense-pkg-RESTAPI/discussions/962. Check the current state before building on it. The packed-text design here is independent of the source: only `get()` and `build()` change if you switch API.

## API calls
`GET /api/v2/status/system`, `GET /api/v2/status/gateways`, `GET /api/v2/system/version`; header `X-API-Key: <key>`; answers are `{"code":200,"status":"ok","data":...}`. Docs: https://pfrest.org/api-docs/ .

## Create a read-only key
1. Install the package for your pfSense version (supported versions: https://pfrest.org/INSTALL_AND_CONFIG/).
2. Create a dedicated user (**System > User Manager > Users > Add**) and give it only the privileges it needs. The package says an API key uses the privileges of the user that generated it.
3. Generate the key as that user: **System > REST API > Keys** (https://github.com/pfrest/pfSense-pkg-RESTAPI/blob/master/docs/AUTHENTICATION_AND_AUTHORIZATION.md). It is shown once.
4. Optional extra safety we used: put the package into its read-only mode (System > REST API > Settings; menu wording from our own setup, verify on your version) so that only GET requests are accepted, whatever the user can do.

## Gotchas
- **Wrong key = lockout risk.** Repeated 401/403 can trigger pfSense login protection (sshguard / login protection). The script stops calling for 10 minutes after one 401/403 (tested).
- Values are text with units (`"8.4ms"`, `"0.0%"`): `num()` strips the unit. A gateway in state `pending` or with 100 % loss is shown as D.
- `uptime` is a sentence ("15 Days 0 Hours 3 Minutes 20 Seconds"), parsed into seconds.
- pfSense has a self-signed certificate by default: `PFSENSE_VERIFY_TLS=0` for a lab, or install a trusted certificate.
- A WAN with no gateway entry has no row at all; if you need "expected WAN missing = down", add a list of expected names and append D rows.

## What the JS expects
`gws` = `state,name,delay_ms,loss_pct,jitter_ms,monitor_ip;...` (U online, W degraded, D down). No ready-made block: copy `10-drives.js`, label `Gateways`, draw one chip per gateway with the delay as its number. `cpu`, `mem`, `temp` work with the stock bar block (labels `CPU`, `Mem`, `Temp`).
