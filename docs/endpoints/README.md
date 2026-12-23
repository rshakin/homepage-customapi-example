# Status-service examples per endpoint type

Each example is a small **status service**: it calls one system's API (or command) with a read-only credential, turns the answer into a flat JSON
document, and serves it on a local port. A Homepage `customapi` widget reads that JSON; `custom.js` draws it (see the main README).
Why a service in between instead of pointing the widget at the system's API directly: the credential stays on the server (never in the browser or in
`services.yaml`), long or nested answers become a few flat fields, slow calls are cached, and several values can be packed into one text field.

Every example folder `services/<name>/` has: `<name>-status.py` (stdlib only, one exception noted below), `<name>-status.service` (systemd),
`env.example` (secret NAMES only), `widget.yaml` (the customapi snippet), `example.json` (invented output) and a test.

**Status words:** *tested (mock)* = the script ran against a local mock of the API or tool, with the test in the folder (`python3 services/<name>/test_*.py`);
this proves the parsing and the packed text, NOT that the real API answers exactly like the mock. *untested sketch* = not run against any API.
Nothing here was run against a real system in this repo's throwaway setup.

## Examples
| Example | Status | Doc | Notes |
|---|---|---|---|
| Proxmox VE | tested (mock) | [proxmox.md](proxmox.md) | `/cluster/resources`, API token with the PVEAuditor role |
| TrueNAS | untested sketch for the API calls (needs a real server and the `websockets` package); `cpu_temp()` and drive rows tested with fixtures | [truenas.md](truenas.md) | JSON-RPC over WebSocket; includes the CPU temperature window gotcha |
| pfSense | tested (mock) | [pfsense.md](pfsense.md) | community REST API package (its maintainers announced it will end: read the doc) |
| nvidia-smi (GPU) | tested (fake `nvidia-smi` script) | [nvidia-smi.md](nvidia-smi.md) | no credentials |
| smartctl (drive temperatures) | tested (fake `smartctl` script with canned JSON) | [smartctl.md](smartctl.md) | needs raw disk access: read the doc |
| Docker | tested (mock Engine API on a unix socket) | [docker.md](docker.md) | use a read-only socket proxy |

## Rules for every example
- Read-only credentials with the smallest rights; secrets only as environment variable NAMES in the repo; the real values live in a root-only `EnvironmentFile`.
- The service binds to `127.0.0.1` (or a private container network) and only serves GET; it never exposes a write or control endpoint.
- Errors: put only the exception class name in the output (exception texts can contain URLs or keys).
- Packed text fields use `,` and `;` as separators, so names are cleaned of both characters.
- Cache and refresh in a background thread; the HTTP handler never calls the upstream API itself.
