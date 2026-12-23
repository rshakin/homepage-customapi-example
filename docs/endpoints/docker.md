# Docker containers (status: tested against a mock Engine API on a unix socket)

**Folder:** `services/docker/` · **Port:** 8706 · **Test:** `python3 services/docker/test_docker.py` (mock server; proves the three calls, health and CPU maths; not run against a real Docker daemon).

## API calls
Docker Engine API, GET only: `/containers/json?all=1`, `/containers/<id>/stats?stream=false&one-shot=true` (needs API 1.41+), `/version`. Docs: https://docs.docker.com/reference/api/engine/ .

## Read-only access: use a socket proxy
Access to `/var/run/docker.sock` is **root on the host**, even if your code only reads (anyone who can reach the socket can start a privileged container). Put a filter in front:
```yaml
# docker-compose.yml on the Docker host
services:
  docker-proxy:
    image: tecnativa/docker-socket-proxy
    environment: { CONTAINERS: 1, POST: 0 }     # allow GET on /containers only (VERSION is allowed by default); everything else is refused
    volumes: ["/var/run/docker.sock:/var/run/docker.sock:ro"]
    networks: [monitoring]
    restart: unless-stopped
networks: { monitoring: { internal: true } }
```
Then set `DOCKER_URL=http://docker-proxy:2375` for the status service (run it as a container on the same network, or publish the proxy on 127.0.0.1 only). Project: https://github.com/Tecnativa/docker-socket-proxy . The systemd unit in this folder uses the raw socket through the `docker` group: acceptable on a single trusted host, but the proxy is the better setup.

## Gotchas
- CPU % is not in the answer: compute it from two polls (`cpu_usage.total_usage` and `system_cpu_usage` deltas times the number of CPUs). The first poll after start shows 0.
- Memory: subtract the page cache (`inactive_file` on cgroup v2, `cache` on v1) from `usage`, as `docker stats` does.
- Health is in the human `Status` text (`(healthy)`, `(unhealthy)`); a restarting or paused container is W.
- `stats` is one call per running container: with 50+ containers raise the refresh interval.
- Rootless Docker uses a different socket path (`$XDG_RUNTIME_DIR/docker.sock`).

## What the JS expects
`ctrs` = `state,name,cpu_pct,mem_mb;...` (U running/healthy, W unhealthy/restarting/paused, D stopped). The stock **Drives** block would read the 3rd field as a temperature, so copy `10-drives.js` into `30-containers.js`, change the label to `Containers`, and change the popup rows to CPU % and memory. Numbers (`running`, `unhealthy`, `total`) are plain widget values.
