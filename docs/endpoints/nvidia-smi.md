# nvidia-smi GPU (status: tested with a fake nvidia-smi script)

**Folder:** `services/nvidia-smi/` · **Port:** 8704 · **Test:** `python3 services/nvidia-smi/test_nvidia.py`. Not run against a real GPU or driver here.

## What it runs
`nvidia-smi --query-gpu=name,temperature.gpu,utilization.gpu,memory.used,memory.total,power.draw,fan.speed --format=csv,noheader,nounits` (read-only). Field list: `nvidia-smi --help-query-gpu`. Docs: https://docs.nvidia.com/deploy/nvidia-smi/index.html .

## Credentials
None. Run the service as an unprivileged user on the host that has the driver. In a container you need the NVIDIA Container Toolkit and a GPU passed through; querying does not need root.

## Gotchas
- Fields can be `[N/A]` (no fan sensor, power not reported on some cards): the script turns them into `-1`; the JS should show "-" for negative numbers.
- The first call after boot can take seconds; a hung driver can block forever: the script uses a 10 s timeout and then reports `D`.
- Several GPUs give one line each; top-level `temp`, `util` etc. are the first GPU only, all GPUs are in `gpus`.
- `power.draw` can be sampled with a delay; a 5 s refresh is plenty. Do not run `nvidia-smi` in a tight loop on a busy GPU.
- Units: memory in MiB, power in W, temperature in C (`nounits` removes the suffixes).

## What the JS expects
`gpus` = `state,name,temp_c,util_pct,mem_used_mb,mem_total_mb,power_w,fan_pct;...`. Numbers (`util`, `temp`, `mem_pct`, `power`) are meant for the stock bar block: label them `CPU`-style names it knows, or add a block for `GPU` and `VRAM`. The `gpus` text can be drawn like drives (one square per GPU, popup with the six numbers).
