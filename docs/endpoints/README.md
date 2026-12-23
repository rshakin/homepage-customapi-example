# Status-service examples per endpoint type

Each example is a small **status service**: it calls one system's API (or command) with a read-only credential, turns the answer into a flat JSON
document, and serves it on a local port. A Homepage `customapi` widget reads that JSON; `custom.js` draws it (see the main README).
Why a service in between instead of pointing the widget at the system's API directly: the credential stays on the server (never in the browser or in
`services.yaml`), long or nested answers become a few flat fields, slow calls are cached, and several values can be packed into one text field.

Every example folder `services/<name>/` has: `<name>-status.py` (stdlib only, shared code in `services/statuslib.py`; TrueNAS also needs the `websockets` package), `<name>-status.service` (systemd),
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
| NVIDIA GPU | tested with saved readings (the complete card in `examples/gpu-card`) | [nvidia-smi.md](nvidia-smi.md) | no credentials; `examples/gpu-card` is the single GPU example |
| smartctl (drive temperatures) | tested (fake `smartctl` script with canned JSON) | [smartctl.md](smartctl.md) | needs raw disk access: read the doc |
| Docker | tested (mock Engine API on a unix socket) | [docker.md](docker.md) | use a read-only socket proxy |

## Install a service
Copy the script and `services/statuslib.py` into `/opt/<name>-status/`, put the variable values in `/etc/<name>-status.env` (owner root, mode 600, names from `env.example`), copy the unit to `/etc/systemd/system/`, then `systemctl enable --now <name>-status`. Default ports are 8702 (TrueNAS), 8703 (pfSense), 8705 (smartctl), 8706 (Docker), 8701 (Proxmox; the GPU card example also defaults to 8701, so set `PORT` if both run on one host).
Rules for every example (read-only credentials, secrets as names only, localhost binding, GET only, errors without details): [AGENTS.md](../../AGENTS.md), section 7.
