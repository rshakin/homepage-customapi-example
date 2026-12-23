# smartctl drive temperatures (status: tested with a fake smartctl script)

**Folder:** `services/smartctl/` · **Port:** 8705 · **Test:** `python3 services/smartctl/test_smartctl.py` (canned JSON in the shape smartctl 7.x prints; not run against real drives).

## What it runs
`smartctl -j --scan`, then per device `smartctl -j -H -A -n standby <device>` (read-only). Docs: https://www.smartmontools.org/ (man page `smartctl`: `-j/--json`, `-n standby`, `-d`, exit status).

## Credentials and rights
No token, but smartctl needs raw device access (root, or the capabilities `CAP_SYS_RAWIO` and `CAP_SYS_ADMIN` for SATA/NVMe). The unit file runs it as root with a bounding set of only those two capabilities, `NoNewPrivileges`, `ProtectSystem=strict` and `ProtectHome`, and the service binds to 127.0.0.1 and only serves GET. The alternative is a sudoers rule that allows exactly the two smartctl command forms and nothing else; do not give a web-facing process general root.

## Gotchas
- `-n standby`: a sleeping disk is NOT woken; smartctl exits with status 2 and no temperature, so the drive is shown as D with `-1`. Do not remove the flag unless you accept disks spinning up every minute.
- Exit status is a bit mask (bit 3 = SMART status failing, bit 2 = a command failed): do not treat a non-zero exit as "no output"; the JSON is still printed. The script reads the JSON and uses `smart_status.passed` for the health.
- USB bridges often need `-d sat` and some give no temperature; behind a RAID controller you need `-d megaraid,N` or similar. The scan list from `--scan` is what is queried.
- NVMe and SATA both give `temperature.current` in smartctl 7.x JSON; older versions (6.x) have no JSON at all.
- Run it once a minute: temperatures change slowly.

## What the JS expects
`drives` = `state,name,temp_c,size_gb,power_on_hours;...` (U ok, W warm or SMART failing, D no reading). This is exactly the format of the stock **Drives** block in this repo (`src/js/10-drives.js`): coloured squares with the temperature and a popup with name, state, temperature, size and power-on days.
