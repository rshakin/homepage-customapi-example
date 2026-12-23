# GPU stats card for Homepage (about 10 minutes)

A card for an NVIDIA graphics card on a [Homepage](https://gethomepage.dev) dashboard: health pill, bars for load, video memory and power, temperature chips,
fan and clock cells, and a hover popup with every figure plus the programs using the GPU. It is the card we run on our own dashboard, with everything specific removed.

![the card](screenshot.png)
![popup](screenshot-popup.png)

`screenshot.png` and `screenshot-popup.png` come from a REAL `nvidia-smi` reading (a GeForce RTX 3090 at idle; host, address and program names removed, programs shown as `process-1`).
`screenshot-hot.png` / `screenshot-hot-popup.png` use INVENTED numbers (busy, warm card) so you can see the colours.

## What is in this folder
| File | What it is |
|---|---|
| `gpu_status.py` | The status service. Python standard library only. Runs `nvidia-smi --query-gpu=... --format=csv`, serves flat JSON at `/gpu` (and `/health`). Read-only. |
| `gpu-status.service` | systemd unit for it (option 1). |
| `docker-compose.yml` | Service in a container with the NVIDIA runtime, plus Homepage (option 2). |
| `docker-compose.demo.yml`, `fixtures/` | Try everything WITHOUT a GPU, from saved readings. |
| `config/services.yaml` | The widget snippet. |
| `config/custom.js` | The card: reads the value Homepage already fetched and redraws it (comments explain each part). |
| `config/custom.css` | The full look, commented. |
| `config/settings.yaml` and the other small yaml files | Only needed for the demo/compose Homepage. |

## Steps
1. **Check the GPU is visible.** On the GPU machine run `nvidia-smi`. You should see a table with your card. No table = fix the driver first; nothing below works without it.
2. **Check the query works.**
   `nvidia-smi --query-gpu=index,name,utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw,fan.speed --format=csv,noheader,nounits`
   should print one line per GPU. (`N/A` for some fields is normal; many cards have no memory temperature.)
3. **Run the status service.** Pick ONE:
   - *systemd, on the GPU machine:* follow the three commands at the top of `gpu-status.service`.
   - *Docker:* install the NVIDIA Container Toolkit, check `docker run --rm --gpus all python:3.12-slim nvidia-smi` prints the table, then `docker compose up -d` in this folder (starts the service and a Homepage).
   - *Quick try without a GPU:* `docker compose -f docker-compose.demo.yml up -d`.
4. **Curl it.** `curl -s http://127.0.0.1:8701/gpu` should print JSON with `"load"`, `"temp"`, `"power"` and a long `"card"` text. If you changed the port use yours.
5. **Add the widget.** Copy the tile from `config/services.yaml` into your own `services.yaml`. Set `url:` to an address the Homepage SERVER can reach (compose service name `gpu-status`, or the machine's LAN address). Keep `label: GPU` and `field: card`.
6. **Add the JS and CSS.** Copy `config/custom.js` and `config/custom.css` into your Homepage `config` folder (next to `services.yaml`). If you already have these files, paste the contents at the end of yours (the JS is one self-contained block).
7. **Reload.** Hard reload the page (Ctrl/Cmd+Shift+R): Homepage caches both files. You do not need to restart Homepage for the YAML change in most installs; if the tile is missing, restart it.
8. **Expected result.** A tile with a chip icon, a green "GPU OK" pill, three bars, five chips (GPU, VRAM, NVENC, NVDEC, State), three cells (GPU fan, Core, Memory) and the card name. Hover any part: the popup opens. Under load the numbers change every 5 seconds without a page reload; above 75 °C the pill turns amber, above 83 °C red with a red outline on the tile (limits are `LIMITS` at the top of `custom.js`).
9. **Second GPU.** Add another tile with `url: .../gpu?gpu=1`.
10. **Hide program names** (if the dashboard is shown to others): set `GPU_MASK_APPS=1` for the service.

## How it works (short)
Homepage's `customapi` widget fetches `/gpu` itself and prints one value box (label `GPU`, value = the packed `card` text). `custom.js` only reads that box
and draws the card beside it; it never fetches anything. Homepage rewrites the value after each refresh; a MutationObserver redraws, ignoring its own edits (`hx-own`) and doing nothing when the numbers are unchanged. Colours and thresholds: the variables at the top of `custom.css` and `LIMITS` in `custom.js`.

## Troubleshooting
1. **Tile shows "API Error" or nothing:** run the curl from step 4 FROM the machine/container running Homepage (`docker compose exec homepage wget -qO- http://gpu-status:8701/gpu`). A `503` means `nvidia-smi` failed inside the service (driver, or container without GPU access).
2. **Plain text like `NVIDIA...|0|1412|...` instead of the card:** `custom.js` did not run. Check that it is in the same folder as `services.yaml`, hard reload, and look at F12 > Console for a red error. The label in `services.yaml` must be exactly `GPU`.
3. **Card looks unstyled:** `custom.css` is missing or cached. Network tab: both files must load with status 200.
4. **Docker: `nvidia-smi: not found` or `could not select device driver`:** the NVIDIA Container Toolkit is not installed or not registered with Docker; use a Debian-based image (not alpine) for the service.
5. **VRAM temperature shows `n/a`:** normal, many cards do not report it (`temperature.memory` is `N/A`). The popup and pill then use the core temperature only.

## Notes
- The service is read-only and has no control endpoints. Keep it on `127.0.0.1` or the container network; do not expose it to the internet.
- Tested with Homepage v2.11.0 (Docker, 2026-12-22) in a Chromium-based browser, with the saved real reading and an invented hot one. A live run on a machine with the service reading `nvidia-smi` directly was not done in the test container (the test host has no GPU); the service was checked against a real `nvidia-smi` answer.
- Homepage class names (`.service-block`, `-label`, `-value`) can change between versions; if the card stops appearing after an update, check them in F12 and adjust `apply()` in `custom.js`.
