# Proxmox VE (status: tested against a mock)

**Folder:** `services/proxmox/` · **Port:** 8701 · **Test:** `python3 services/proxmox/test_proxmox.py` (mock API; proves parsing, the token header and GET-only).

## API calls
- `GET {PVE_URL}/api2/json/cluster/resources` returns every node, guest (`qemu`, `lxc`) and storage with usage counters. It also works on a single node without a cluster.
- `GET {PVE_URL}/api2/json/version`.
- Header: `Authorization: PVEAPIToken=<user>@<realm>!<tokenname>=<secret>`.
- Docs: https://pve.proxmox.com/wiki/Proxmox_VE_API (API tokens), the API viewer https://pve.proxmox.com/pve-docs/api-viewer/ (`/cluster/resources`).

## Create a read-only token (least rights)
GUI: **Datacenter > Permissions > Users > Add** (user `monitor`, realm *Proxmox VE authentication server*, no password needed) ·
**Datacenter > Permissions > API Tokens > Add** (user `monitor@pve`, token ID `homepage`, leave **Privilege Separation** ticked) ·
**Datacenter > Permissions > Add > API Token Permission** (path `/`, the token, role **PVEAuditor**, Propagate on). Copy the secret now: it is shown once.
CLI on a node:
```
pveum user add monitor@pve
pveum user token add monitor@pve homepage --privsep 1
pveum acl modify / --tokens 'monitor@pve!homepage' --roles PVEAuditor
```
PVEAuditor is read-only (audit privileges only). With Privilege Separation ticked the token has NO rights until you give it the ACL above: that is the intended safe default.

## Gotchas
- Proxmox uses its own certificate authority: trust it with `PVE_CA_FILE`, or `PVE_VERIFY_TLS=0` for a lab only.
- `cpu` is a fraction (0.03 = 3 %), `mem` and `maxmem` are bytes, `disk`/`maxdisk` bytes; stopped guests report zeros.
- Any cluster node answers for the whole cluster; if you want fail-over, try several hosts in order.
- Guest names can contain commas: the script cleans them because the packed text uses `,` and `;`.
- A token created with Privilege Separation off inherits the user's rights: then keep the user itself on PVEAuditor only.

## What the JS expects
`guests` = `state,name,vmid,node,cpu_pct,mem_used_mb,mem_max_mb,type;...` (U running, D stopped). No ready-made block: copy `src/js/10-drives.js`, change the label to `Guests` and read the fields in this order (squares coloured by state, popup rows name / node / CPU / memory). The numeric fields (`running`, `nodes_online`, `storage_max_pct`) work with the stock CPU/Mem/Temp bar block if you label them `CPU`, `Mem` or `Temp`, or with a new label and a small block.
