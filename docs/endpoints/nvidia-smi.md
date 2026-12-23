# NVIDIA GPU (status: tested with saved readings, see `examples/gpu-card`)

The GPU example is the complete card in [`examples/gpu-card`](../../examples/gpu-card/README.md): status service `gpu_status.py` (runs `nvidia-smi --query-gpu=... --format=csv`, read-only), systemd unit, compose files, widget, custom.js/css, fixtures for trying it without a GPU, and its own troubleshooting. This page only lists what is specific to the endpoint.

- **Call:** `nvidia-smi --query-gpu=<fields> --format=csv,noheader,nounits`; field list from `nvidia-smi --help-query-gpu`; docs https://docs.nvidia.com/deploy/nvidia-smi/index.html .
- **Credentials:** none. Run as an unprivileged user on the host with the driver; in a container use the NVIDIA Container Toolkit.
- **Gotchas:** fields can be `[N/A]` (no fan sensor, no memory temperature): show "n/a", never zero. A hung driver can block the call forever: use a timeout. Several GPUs print one line each. Do not poll faster than every few seconds. Memory is in MiB, power in W, `nounits` drops the suffixes.
- **What the JS expects:** one packed text value, parsed by `parse()` in `examples/gpu-card/config/custom.js`.
