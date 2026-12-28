# Setiadyslab Infrastructure

## Overview

Single-node homelab running on an Intel NUC, managed via Docker Swarm. All external access is routed through a Cloudflare Tunnel — no open inbound ports on the router.

- **Host OS:** Linux (Debian/Ubuntu)
- **Orchestration:** Docker Swarm (single node, manager)
- **Domain:** `setiady.com` (MataJaga uses `kodeku.app`)
- **Remote access:** Cloudflare Zero Trust Tunnel (cloudflared as native systemd service)

---

## Hardware

| Component | Detail                                                     |
|-----------|------------------------------------------------------------|
| Device    | Intel NUC                                                  |
| BIOS      | AC Power Recovery → Power On (auto-boots after power loss) |

---

## Networking

### Docker Networks

| Network                | Driver                         | Purpose                                           |
|------------------------|--------------------------------|---------------------------------------------------|
| `shared-network`       | overlay (attachable, external) | Services reachable by cloudflared and cross-stack |
| `sugarradar-internal`  | overlay                        | Internal sugarradar-staging services only         |
| `sugarradar-production-internal` | overlay                   | Internal sugarradar-production services only      |
| `matajaga-staging-internal` | overlay                   | Internal matajaga-staging services only           |
| `matajaga-site`        | overlay                        | The pretend store site; not connected to MataJaga |
| `gitea-internal`       | overlay                        | Internal Gitea + DB only                          |
| `n8n-internal`         | overlay                        | Internal n8n + DB only                            |
| `agent_network`        | overlay                        | Portainer agent communication                     |

> **Rule:** Any service that needs to be exposed via Cloudflare Tunnel must be on `shared-network`.

### Cloudflare Tunnel

cloudflared runs as a native **systemd service** (not Docker) so it can reach host-exposed ports via `localhost` and is immune to Docker network changes.

```
systemctl status cloudflared
```

The tunnel is remotely managed, and its ingress rules, DNS records and Access apps are defined as code in [`cloudflare/routes.yaml`](cloudflare/routes.yaml) and applied with OpenTofu. **Don't edit Public Hostnames in the dashboard**: the next apply reverts it. See [`cloudflare/README.md`](cloudflare/README.md).

Routes point at `127.0.0.1:<port>`, never `localhost` (see the IPv6 gotcha under lajula.app). Admin tools without their own auth sit behind Cloudflare Access (`access: true`).

Verify every route end to end (live tunnel config ↔ routes.yaml, origin, public URL):

```
./cloudflare/scripts/check-routes.py
```

---

## Port Glossary

### Port Range Scheme

| Range     | Owner                                                        |
|-----------|--------------------------------------------------------------|
| 1025      | mailpit SMTP (special case — standard dev SMTP port)         |
| 2222      | gitea SSH (special case — standard containerized git SSH)    |
| 3000–3099 | Infrastructure services                                      |
| 4000–4099 | Automation & workflow tools                                   |
| 8000–8099 | SugarRadar Staging                                           |
| 8100–8199 | SugarRadar Production                                        |
| 8200–8299 | lajula.app                                                   |
| 8300–8399 | MataJaga Staging                                             |
| 9000–9099 | Ops tools *(portainer stays at 9443 — standard portainer port)* |

### Host-Exposed Ports

| Host Port | Container Port | Service                               | Stack              |
|-----------|----------------|---------------------------------------|--------------------|
| 2222      | 22             | `gitea` SSH                           | gitea              |
| 3000      | 3000           | `gitea`                               | gitea              |
| 3025      | 8025           | `mailpit` web UI                      | mailpit            |
| 1025      | 1025           | `mailpit` SMTP                        | mailpit            |
| 9443      | 9443           | `portainer` (localhost only)          | portainer          |
| 8000      | 8080           | `sugarradar-staging-sucrose` API      | sugarradar-staging |
| 8001      | 80             | `sugarradar-staging-glucose` frontend | sugarradar-staging |
| 8002      | 3000           | `sugarradar-staging-dbgate` DB admin  | sugarradar-staging |
| 8003      | 8080           | `sugarradar-staging-asynqmon`         | sugarradar-staging |
| 4000      | 5678           | `n8n` web UI                          | n8n                |
| 8100      | 8080           | `sugarradar-production-sucrose` API         | sugarradar-production |
| 8101      | 80             | `sugarradar-production-glucose` frontend    | sugarradar-production |
| 8102      | 3000           | `sugarradar-production-dbgate` DB admin     | sugarradar-production |
| 8103      | 8080           | `sugarradar-production-asynqmon`            | sugarradar-production |
| 8200      | 80             | `lajuladotapp` web service            | lajuladotapp       |
| 8300      | 8080           | `matajaga-staging-api`                | matajaga-staging   |
| 8301      | 80             | `matajaga-staging-web`                | matajaga-staging   |
| 8302      | 3000           | `matajaga-staging-dbgate` DB admin    | matajaga-staging   |
| 8303      | 8080           | `matajaga-staging-asynqmon`           | matajaga-staging   |
| 8304      | 9010           | `matajaga-staging-storage` video (S3) | matajaga-staging   |
| 8305      | 8080           | `matajaga-site-connector` fake CCTV   | matajaga-site      |
| 9001      | 3000           | `observability-grafana` dashboards    | observability      |
| 9002      | 8090           | `beszel` monitoring dashboard         | beszel             |

### Internal-Only (no host binding)

| Container Port | Service                       | Reachable via                 |
|----------------|-------------------------------|-------------------------------|
| 5432           | `sugarradar-staging-postgres` | `sugarradar-internal` network      |
| 6379           | `sugarradar-staging-redis`    | `sugarradar-internal` network      |
| 5432           | `sugarradar-production-postgres`    | `sugarradar-production-internal` network |
| 6379           | `sugarradar-production-redis`       | `sugarradar-production-internal` network |
| 5432           | `matajaga-staging-postgres`   | `matajaga-staging-internal` network |
| 6379           | `matajaga-staging-redis`      | `matajaga-staging-internal` network |
| 5432           | `gitea-db`                    | `gitea-internal` network      |
| 5432           | `n8n-postgres`                | `n8n-internal` network        |

---

## Stacks

### 1. Portainer (`portainer-agent-stack.yml`)

Container management UI with Swarm agent.

| Container   | Image                        | Network                           | Notes                     |
|-------------|------------------------------|-----------------------------------|---------------------------|
| `portainer` | `portainer/portainer-ce:lts` | `agent_network`, `shared-network` | HTTPS on `127.0.0.1:9443` |
| `agent`     | `portainer/agent:lts`        | `agent_network`                   | Global mode (all nodes)   |

Cloudflare route: `portainer.setiady.com` → `https://127.0.0.1:9443` (HTTPS, no TLS verify)

---

### 2. Gitea (`docker-compose.gitea.yaml`)

Self-hosted Git + container registry (`localhost:3000`).

| Container  | Image                | Network                            | Notes                 |
|------------|----------------------|------------------------------------|-----------------------|
| `gitea`    | `gitea/gitea:latest` | `shared-network`, `gitea-internal` | HTTP :3000, SSH :2222 |
| `gitea-db` | `postgres:16-alpine` | `gitea-internal`                   | Internal only         |

Cloudflare route: `gitea.setiady.com` → `127.0.0.1:3000`

#### Resource Limits

| Container  | Memory | CPU |
|------------|--------|-----|
| `gitea`    | 1 GB   | 2.0 |
| `gitea-db` | 512 MB | 1.0 |

**Env vars required:**
- `GITEA_DB_PASSWORD`

---

### 3. Mailpit (`docker-compose.mailpit.yaml`)

Shared SMTP mail catcher for all app stacks in development/staging. Any service on `shared-network` can send mail to `mailpit:1025`.

| Container | Image                    | Network          | Notes                    |
|-----------|--------------------------|------------------|--------------------------|
| `mailpit` | `axllent/mailpit:latest` | `shared-network` | Web :3025, SMTP :1025    |

Cloudflare route: `mailpit.setiady.com` → `127.0.0.1:3025` (behind Access)

#### Resource Limits

| Container | Memory | CPU |
|-----------|--------|-----|
| `mailpit` | 128 MB | 0.5 |

**Usage in app stacks:**
```
SMTP_HOST=mailpit
SMTP_PORT=1025
```

---

### 4. Glances (standalone container)

System monitoring. Not a Swarm stack — requires `--pid host` and `--privileged` which Swarm does not support.

The dashboard is customized via `glances/glances.conf` in this repo. It tunes thresholds for the 22-core / 30 GiB host, disables noisy plugins (wifi, raid, smart, ports, irq, gpu, amps, ip, now), filters network interfaces to physical NICs, watches `/var/lib/docker/volumes` and `/var/lib/docker/containers` via the folders plugin, and shows host filesystem usage by bind-mounting `/` at `/rootfs:ro` (so the FS panel reports the real 1.8 TB disk, not the container's overlay).

UI tweaks live in `glances/index.html` — a custom version of the SPA shell with a `<style>` block injecting CSS that Glances' bundled JS doesn't expose otherwise (currently: row-hover highlight on the containers panel, matching the processlist behavior).

To deploy or update, copy the conf to the host and (re)create the container:

```bash
# From repo root:
scp glances/glances.conf dennysetiady@<host>:~/glances/glances.conf
scp glances/index.html  dennysetiady@<host>:~/glances/index.html

# On the host:
docker stop glances && docker rm glances
docker run -d --restart unless-stopped \
  --pid host --privileged \
  --security-opt label=disable \
  --network shared-network \
  -p 127.0.0.1:61208:61208 \
  -v /var/run/docker.sock:/var/run/docker.sock:ro \
  -v /etc/os-release:/etc/os-release:ro \
  -v ~/glances/glances.conf:/etc/glances/glances.conf:ro \
  -v ~/glances/index.html:/app/glances/outputs/static/templates/index.html:ro \
  -v /var/lib/docker:/var/lib/docker:ro \
  -v /:/rootfs:ro \
  -e GLANCES_OPT="-w -C /etc/glances/glances.conf" \
  --name glances \
  nicolargo/glances:latest-full
```

After editing only `glances.conf`, `docker restart glances` is enough — no need to recreate.

Cloudflare route: `glances.setiady.com` → `127.0.0.1:61208` (behind Access)

---

### 5. lajula.app (`docker-compose.lajuladotapp.yaml`)

| Container      | Image                                             | Network          | Port (host) |
|----------------|---------------------------------------------------|------------------|-------------|
| `lajuladotapp` | `localhost:3000/lajuladotapp/lajuladotapp:latest` | `shared-network` | 8200        |

Port range: **8200–8299**. The image is nginx and listens on container port `80`, published on host `8200`.

Cloudflare route: `lajula.app` → `127.0.0.1:8200`

> **Gotcha:** Docker's Swarm ingress mesh binds the IPv6 wildcard but does not route IPv6. `curl http://localhost:8200` resolves to `::1` first and hangs with 0 bytes; `curl http://127.0.0.1:8200` returns 200. This affects **every** published Swarm port on this host, not just lajula.app — use `127.0.0.1` when testing locally.

---

### 6. n8n (`docker-compose.n8n.yaml`)

Workflow automation platform backed by PostgreSQL.

#### Services

| Container     | Image                | Network(s)                     | Port (host) |
|---------------|----------------------|--------------------------------|-------------|
| `n8n`         | `n8nio/n8n:latest`   | `shared-network`, `n8n-internal` | 4000        |
| `n8n-postgres`| `postgres:16-alpine` | `n8n-internal`                 | —           |
| `n8n-postgres-exporter` | see [Observability](#9-observability-docker-composeobservabilityyaml) | `shared-network`, `n8n-internal` | — |

Cloudflare route: `n8n.setiady.com` → `127.0.0.1:4000`

#### Resource Limits

| Container      | Memory | CPU |
|----------------|--------|-----|
| `n8n`          | 1 GB   | 2.0 |
| `n8n-postgres` | 512 MB | 1.0 |

#### Key Env Vars

| Variable              | Example Value         | Notes                                        |
|-----------------------|-----------------------|----------------------------------------------|
| `POSTGRES_DB`         | `n8n`                 |                                              |
| `POSTGRES_USER`       | `n8n`                 |                                              |
| `POSTGRES_PASSWORD`   | *(secret)*            | Set in Portainer                             |
| `N8N_ENCRYPTION_KEY`  | *(secret)*            | `openssl rand -hex 32` — store permanently   |
| `N8N_HOST`            | `n8n.setiady.com`     |                                              |
| `WEBHOOK_URL`         | `https://n8n.setiady.com` |                                          |
| `GENERIC_TIMEZONE`    | `Asia/Jakarta`        |                                              |

---

### 7. SugarRadar Staging (`docker-compose.sugarradar-staging.yaml`)

Full staging environment for the SugarRadar app.

#### Services

| Container                      | Image                                                | Network(s)                              | Port (host) |
|--------------------------------|------------------------------------------------------|-----------------------------------------|-------------|
| `sugarradar-staging-sucrose`   | `localhost:3000/sugarradar/sucrose:0.0.1`            | `shared-network`, `sugarradar-internal` | 8000        |
| `sugarradar-sucrose-worker`    | `localhost:3000/sugarradar/sucrose-worker:0.0.1`     | `sugarradar-internal`                   | —           |
| `sugarradar-sucrose-scheduler` | `localhost:3000/sugarradar/sucrose-scheduler:0.0.1`  | `sugarradar-internal`                   | —           |
| `sugarradar-staging-glucose`   | `localhost:3000/sugarradar/glucose:0.0.1`            | `shared-network`, `sugarradar-internal` | 8001        |
| `sugarradar-staging-postgres`  | `postgres:16-alpine`                                 | `sugarradar-internal`                   | —           |
| `sugarradar-staging-redis`     | `redis:7-alpine`                                     | `sugarradar-internal`                   | —           |
| `sugarradar-staging-dbgate`    | `dbgate/dbgate:7.1.9`                                | `shared-network`, `sugarradar-internal` | 8002        |
| `sugarradar-staging-asynqmon`  | `hibiken/asynqmon:0.7.2`                             | `shared-network`, `sugarradar-internal` | 8003        |
| `sugarradar-staging-postgres-exporter`, `sugarradar-staging-redis-exporter` | see [Observability](#9-observability-docker-composeobservabilityyaml) | `shared-network`, `sugarradar-internal` | — |

#### Service Roles

- **sucrose** — Go REST API backend
- **sucrose-worker** — Background job processor (Asynq)
- **sucrose-scheduler** — Periodic task scheduler
- **glucose** — Frontend (Vite/React)
- **dbgate** — Database + Redis admin UI
- **asynqmon** — Asynq queue monitor UI

#### Resource Limits

| Container                      | Memory | CPU |
|--------------------------------|--------|-----|
| `sugarradar-staging-sucrose`   | 512 MB | 2.0 |
| `sugarradar-sucrose-worker`    | 512 MB | 2.0 |
| `sugarradar-sucrose-scheduler` | 256 MB | 1.0 |
| `sugarradar-staging-postgres`  | 512 MB | 1.0 |
| `sugarradar-staging-redis`     | 256 MB | 0.5 |
| `sugarradar-staging-glucose`   | 256 MB | 0.5 |
| `sugarradar-staging-dbgate`    | 256 MB | 0.5 |
| `sugarradar-staging-asynqmon`  | 128 MB | 0.5 |

#### Cloudflare Routes

| Hostname                           | URL              | Service          |
|------------------------------------|------------------|------------------|
| `staging-sucrose.sugarradar.com`   | `127.0.0.1:8000` | sucrose API      |
| `staging-glucose.sugarradar.com`   | `127.0.0.1:8001` | glucose frontend |
| `staging-dbgate.sugarradar.com`    | `127.0.0.1:8002` | dbgate (Access)  |
| `staging-asynqmon.sugarradar.com`  | `127.0.0.1:8003` | asynqmon (Access)|

#### Key Env Vars

| Variable        | Example Value                   | Notes                                   |
|-----------------|---------------------------------|-----------------------------------------|
| `POSTGRES_HOST` | `sugarradar-staging-postgres`   | Must use container name, not `postgres` |
| `POSTGRES_PORT` | `5432`                          |                                         |
| `POSTGRES_DB`   | `sugarradar`                    |                                         |
| `REDIS_ADDR`    | `sugarradar-staging-redis:6379` | Must use container name                 |
| `SMTP_HOST`     | `mailpit`                       | Shared mailpit on `shared-network`      |
| `SMTP_PORT`     | `1025`                          |                                         |
| `AI_PROVIDER`   | `gemini`                        |                                         |
| `SPACES_REGION` | `sgp1`                          | DigitalOcean Spaces                     |

---

### 8. SugarRadar Production (`docker-compose.sugarradar-production.yaml`)

Production environment for the SugarRadar app with automated database backups.

#### Services

| Container                          | Image                                                    | Network(s)                                   | Port (host) |
|------------------------------------|----------------------------------------------------------|----------------------------------------------|-------------|
| `sugarradar-production-sucrose`          | `localhost:3000/sugarradar/sucrose:0.0.1`                | `shared-network`, `sugarradar-production-internal` | 8100        |
| `sugarradar-production-sucrose-worker`   | `localhost:3000/sugarradar/sucrose-worker:0.0.1`         | `sugarradar-production-internal`                   | —           |
| `sugarradar-production-sucrose-scheduler`| `localhost:3000/sugarradar/sucrose-scheduler:0.0.1`      | `sugarradar-production-internal`                   | —           |
| `sugarradar-production-glucose`          | `localhost:3000/sugarradar/glucose:0.0.1`                | `shared-network`, `sugarradar-production-internal` | 8101        |
| `sugarradar-production-postgres`         | `postgres:16-alpine`                                     | `sugarradar-production-internal`                   | —           |
| `sugarradar-production-redis`            | `redis:7-alpine`                                         | `sugarradar-production-internal`                   | —           |
| `sugarradar-production-pg-backup`        | `prodrigestivill/postgres-backup-local:16-alpine`        | `sugarradar-production-internal`                   | —           |
| `sugarradar-production-dbgate`           | `dbgate/dbgate:7.1.9`                                    | `shared-network`, `sugarradar-production-internal` | 8102        |
| `sugarradar-production-asynqmon`         | `hibiken/asynqmon:0.7.2`                                 | `shared-network`, `sugarradar-production-internal` | 8103        |
| `sugarradar-production-postgres-exporter`, `sugarradar-production-redis-exporter` | see [Observability](#9-observability-docker-composeobservabilityyaml) | `shared-network`, `sugarradar-production-internal` | — |

#### Resource Limits

| Container                           | Memory | CPU |
|-------------------------------------|--------|-----|
| `sugarradar-production-sucrose`           | 512 MB | 2.0 |
| `sugarradar-production-sucrose-worker`    | 512 MB | 2.0 |
| `sugarradar-production-sucrose-scheduler` | 256 MB | 1.0 |
| `sugarradar-production-postgres`          | 512 MB | 1.0 |
| `sugarradar-production-redis`             | 256 MB | 0.5 |
| `sugarradar-production-pg-backup`         | 256 MB | 0.5 |
| `sugarradar-production-glucose`           | 256 MB | 0.5 |
| `sugarradar-production-dbgate`            | 256 MB | 0.5 |
| `sugarradar-production-asynqmon`          | 128 MB | 0.5 |

#### Database Backup

Automated PostgreSQL backups using `postgres-backup-local`:

| Setting              | Value   |
|----------------------|---------|
| Schedule             | Daily   |
| Keep daily backups   | 7 days  |
| Keep weekly backups  | 4 weeks |
| Keep monthly backups | 6 months|
| Backup volume        | `sugarradar-production-pg-backups` |

Backups are stored as compressed SQL dumps in the `sugarradar-production-pg-backups` volume.

To restore a backup:
```bash
# List available backups
docker exec sugarradar-production-pg-backup ls /backups/sugarradar

# Restore a specific backup
docker exec -i sugarradar-production-postgres pg_restore -U <user> -d <db> < backup_file.sql
# Or for plain SQL dumps:
docker exec -i sugarradar-production-postgres psql -U <user> -d <db> < backup_file.sql.gz
```

#### Cloudflare Routes

| Hostname                      | URL              | Service          |
|-------------------------------|------------------|------------------|
| `sucrose.sugarradar.com`      | `127.0.0.1:8100` | sucrose API      |
| `sugarradar.com`              | `127.0.0.1:8101` | glucose frontend |
| `dbgate.sugarradar.com`       | `127.0.0.1:8102` | dbgate (Access)  |
| `asynqmon.sugarradar.com`     | `127.0.0.1:8103` | asynqmon (Access)|

#### Key Env Vars

| Variable        | Example Value                | Notes                                             |
|-----------------|------------------------------|---------------------------------------------------|
| `POSTGRES_HOST` | `sugarradar-production-postgres`   | Must use container name, not `postgres`           |
| `POSTGRES_PORT` | `5432`                       |                                                   |
| `POSTGRES_DB`   | `sugarradar`                 | Use a separate DB name from staging               |
| `REDIS_ADDR`    | `sugarradar-production-redis:6379` | Must use container name                           |
| `DBGATE_LOGIN`  | *(dbgate username)*          | Basic auth for dbgate.sugarradar.com         |
| `DBGATE_PASSWORD` | *(dbgate password)*        | Basic auth for dbgate.sugarradar.com         |
| `SMTP_HOST`     | *(real SMTP provider)*       | Do NOT use mailpit — use a real email provider    |
| `SMTP_PORT`     | `587`                        |                                                   |
| `AI_PROVIDER`   | `gemini`                     |                                                   |
| `LOG_LEVEL`     | `info`                       | Avoid `debug` in production                       |
| `SPACES_REGION` | `sgp1`                       | Use a separate bucket from staging                |

#### Key Differences from Staging

- Image tag: `:stable` instead of `:latest` — push tested images as `:stable` before deploying
- SMTP: use a real email provider (not mailpit)
- Separate Docker volumes, network, and env vars in Portainer
- Automated daily database backups with retention

---

### 10. SugarRadar GitHub Runner (`docker-compose.sugarradar-gh-runner.yaml`)

Self-hosted GitHub Actions runner registered to the `lajuladotapp/sugarradar` repo. Runs in a privileged container (required for KVM/nested virtualization workloads). No host ports — runner reaches GitHub via outbound HTTPS only.

**Not a Swarm stack.** Swarm strips the `devices:` and `device_cgroup_rules:` compose keys, so it can't grant cgroup access to `/dev/kvm`. On cgroup v2 hosts (Ubuntu 22.04+), `privileged: true` alone is not enough — device control is BPF-managed and requires an explicit cgroup rule. We therefore deploy this stack via plain `docker compose up -d` on the host, not via Portainer/Swarm.

#### Services

| Container              | Image                          | Network(s) | Port (host) |
|------------------------|--------------------------------|------------|-------------|
| `sugarradar-gh-runner` | `myoung34/github-runner:latest` | default    | —           |

#### Resource Limits

| Container              | Memory limit | CPU limit |
|------------------------|--------------|-----------|
| `sugarradar-gh-runner` | 16 GB        | 4.0       |

#### PAT secret

The runner needs a GitHub fine-grained PAT (repo Administration: Read/Write) to register itself. Store it on the host at `~/secrets/gh_runner_pat`, root-owned, mode `0600`. Compose mounts it into the container at `/run/secrets/gh_runner_pat`.

```bash
mkdir -p ~/secrets && chmod 700 ~/secrets
printf '%s' "<your-PAT>" > ~/secrets/gh_runner_pat
chmod 600 ~/secrets/gh_runner_pat
```

#### Key Env Vars (configured in the compose file)

| Variable        | Value                                                |
|-----------------|------------------------------------------------------|
| `REPO_URL`      | `https://github.com/lajuladotapp/sugarradar`         |
| `RUNNER_NAME`   | `sugarradar-setiadyslabs-1`                          |
| `RUNNER_SCOPE`  | `repo`                                               |
| `LABELS`        | `self-hosted,linux,kvm`                              |

#### Deploy / update

From the repo root on the host:

```bash
docker compose -f docker-compose.sugarradar-gh-runner.yaml up -d
docker compose -f docker-compose.sugarradar-gh-runner.yaml logs -f
docker compose -f docker-compose.sugarradar-gh-runner.yaml down  # to stop
```

The container is still visible in Portainer's "Containers" tab — you just can't manage the *stack* from Portainer.

#### Stability design: systemd owns the container, not Docker's restart policy

Every crash loop this runner has had traces to one fact: **Docker *restarts* an
existing container on boot, it does not recreate it.** A restart preserves the
writable layer (stale `.runner`/`.credentials` registration state) and preserves
network attachments (orphan `github_network_*` bridges). Both recurring bugs are
symptoms of that single behaviour, which is why patching the `rm` list kept
producing a new variant of the same failure.

The fix is to make recreation the default. `systemd/` in this repo holds:

| Unit | Cadence | Purpose |
|------|---------|---------|
| `sugarradar-gh-runner.service` | boot | `up -d --force-recreate` — clean layer, no stale state, no orphan networks. `ExecStop` runs `down` so the deregister trap unregisters cleanly. |
| `sugarradar-gh-runner-watchdog.timer` | every 2 min | Detects and repairs a broken runner unattended. |
| `sugarradar-gh-runner-maintenance.timer` | Sun 04:00 | Re-pulls the image (only recreates if it changed) and clears orphan networks. |

Install or re-install after editing anything under `systemd/`:

```bash
sudo ./systemd/install.sh
sudo systemctl start sugarradar-gh-runner   # hands the running container over (recreates it)
```

**Use `sudo systemctl restart sugarradar-gh-runner`, not `docker restart`.** A bare
`docker restart` reuses the dirty layer and is precisely what triggers the crash loop.

The watchdog handles the conditions that have actually occurred here — container
missing, crash-looping, `already configured` in the logs, `cannot receive messages`
(deprecated version → pulls before recreating), and an unhealthy healthcheck. It
never recreates while a job is in flight, and a 15-minute cooldown stops a recreate
storm: if the same fault recurs inside the cooldown it logs `NEEDS A HUMAN` and stops
touching the container.

```bash
journalctl -u sugarradar-gh-runner-watchdog -f      # watch it
systemctl list-timers 'sugarradar-*'                # confirm timers are armed
```

Why this matters: the Aug–Sep crash loop ran for roughly three weeks undetected
because nothing watched the runner and no alert rules exist anywhere on this host.
The watchdog closes that gap by repairing rather than paging.

#### Known failure mode: orphaned job networks hang downloads

A finished Actions job leaves its `github_network_*` bridge behind with the runner
still attached (`docker restart` preserves attachments, and nothing detaches them).
This is not cosmetic. It leaves the runner **multi-homed**, and a later job's
outbound connection can pick the dead bridge as its source address.

Observed on 2026-09-07: `Integration Tests` finished at 17:07 leaving
`github_network_a365…` (10.96.1.0/24) attached with only the runner on it. The next
job's `actions/setup-java` step opened its JDK download from **10.96.1.4** — that
orphan — got 2.1 MB of a 193 MB tarball, and the connection died. The socket sat in
`FIN_WAIT2`, node sat in `ep_poll`, and because `setup-java` sets no read timeout the
step hung for 51 minutes with zero CPU and would have run to the 6-hour job timeout.

Meanwhile a plain `curl` of the same URL from the same container ran at 3.4 MB/s —
general connectivity looks perfectly healthy while jobs hang, which is what makes
this one hard to spot.

Diagnosing a hung step:

```bash
# is it doing anything at all? (ticks not advancing == hung, not slow)
docker exec sugarradar-gh-runner sh -c 'awk "{print \$14+\$15}" /proc/<pid>/stat'
# what is it blocked on? decode local/remote addr and TCP state (05 == FIN_WAIT2)
docker exec sugarradar-gh-runner sh -c 'ls -l /proc/<pid>/fd | grep socket'
docker inspect sugarradar-gh-runner --format '{{range $k,$v := .NetworkSettings.Networks}}{{$k}} {{$v.IPAddress}}
{{end}}'
```

The runner should normally be attached to `sugarradar-gh-runner_default` **only**.
Anything else while idle is an orphan. The watchdog now removes them every 2 minutes
whenever no job is in flight — the idle guard matters, because a job that is still
attaching its service containers briefly looks identical to an orphan.

`cleanup-gh-runner-networks.sh` remains for manual use and is also run by the weekly
maintenance timer.

#### Known failure mode: crash loop after an ungraceful reboot

The entrypoint clears `/actions-runner/.runner*` and `.credentials*` before handing off
to the image's `/entrypoint.sh`. Do not remove that `rm`, and keep it as globs — see the
note below on why enumerating filenames kept failing. With the systemd units installed
this is now defence-in-depth rather than the primary guard, since the container is
recreated from a clean layer on every boot.

Why: `myoung34/github-runner`'s no-reuse path removes `.runner` but **not** the
`.credentials` files or `.runner_migrated`. Its `deregister_runner` SIGTERM trap normally
cleans these up on shutdown, so a clean stop is fine. But an ungraceful shutdown (power
loss, or Docker's stop timeout killing it mid-deregistration) leaves them in the
container's writable layer. Since Docker *restarts* the existing container on boot rather
than recreating it, that stale state survives and every start fails with:

```
Cannot configure the runner because it is already configured.
An error occurred: Value cannot be null. (Parameter 'configuredSettings')
```

`.runner_migrated` matters on its own and is the easy one to miss: the runner's
`IsConfigured()` is true if **either** `.runner` **or** `.runner_migrated` exists. Clearing
only `.runner` therefore still trips the "already configured" branch, which then fails
loading settings that are no longer there — the `configuredSettings` null above. An `rm`
list that omits `.runner_migrated` looks correct and fixes nothing.

This exited 2 roughly once a minute (~1,430 restarts/day, confirmed in Loki). Re-registration
is safe to repeat — `config.sh` replaces a same-named runner. After a hard kill you may also
see `A session for this runner already exists` / `Conflict. Retrying until reconnected` for a
couple of minutes while GitHub's orphaned session expires; that is self-healing and needs no
action.

Symptoms to check if it recurs:

```bash
docker inspect sugarradar-gh-runner --format '{{.RestartCount}} {{.State.ExitCode}}'
docker diff sugarradar-gh-runner | grep -E '/actions-runner/\.(runner|runner_migrated|credentials)'
```

#### Keep the runner image fresh — GitHub deprecates old runner versions

`DISABLE_AUTO_UPDATE=true` pins the runner to whatever version is baked into the image, so a
stale `myoung34/github-runner:latest` layer eventually stops working outright:

```
Current runner version: '2.334.0'
An error occurred: Runner version v2.334.0 is deprecated and cannot receive messages.
```

This is a *second, independent* failure from the crash loop above — the runner registers,
reaches `Listening for Jobs`, and then silently accepts no work. Fix by pulling and recreating:

```bash
docker pull myoung34/github-runner:latest
docker compose -f docker-compose.sugarradar-gh-runner.yaml up -d --force-recreate
```

Because auto-update is disabled, this needs doing periodically — not just when something breaks.

#### Thermal impact of the crash loop

The crash loop is not only noisy, it cooks the CPU. Each restart runs a full `config.sh`
(dotnet startup + RSA keygen + GitHub API calls), which is a short, intense, single-core
burst about once a minute. Average CPU stays near-idle (~1.7%), so it hides from load-based
alerting, but the package temperature does not hide:

| Period                       | Package temp (avg) | Host CPU |
|------------------------------|--------------------|----------|
| Aug 8–15 (before)            | ~49 °C             | ~0.7 %   |
| Aug 16 – Sep 7 (crash loop)  | ~86 °C, peaks 100 °C | ~1.5 %   |
| After the fix                | ~52 °C             | ~1.3 %   |

Sustained package throttling was real, not a sensor artifact — `package_throttle_count`
reached ~966,000 events and ~15.5 h cumulative throttle time on a single boot. Both beszel
and raw `hwmon` agreed on the readings.

Watch it with:

```bash
grep . /sys/devices/system/cpu/cpu0/thermal_throttle/*
for h in /sys/class/hwmon/hwmon*; do n=$(cat $h/name); for f in $h/temp*_label; do \
  echo "$n $(cat $f) $(($(cat ${f%_label}_input)/1000))C"; done; done
```

Note the cores are an Intel Core Ultra 7 155H (ASUS NUC): `Package id 0` tracks the die hot
spot, so it reads well above the per-core average during bursty loads. Judge health by the
package figure and the throttle counters, not by average CPU%.

#### Related: how often promtail lists the containers

Promtail asks Docker for the list of containers every `refresh_interval`
(`observability/promtail/promtail.yaml`). With about 55 containers, each request makes
`dockerd` and `containerd` work on about 6 cores at once for a moment. Measured on
2026-12-28 at 5s: about 40% of everything the idle host did. It is 1m now, so the logs of
a new container can start up to a minute late, and one that stops sooner may not be logged.
Prometheus also measures once a minute (30s before), for the same reason.

#### Related: health checks

Docker starts a new process in the container for every health check, which is a short
burst of work. The Redis checks (every 5s) and Postgres checks (every 10s) added up to
about one a second. They run every 30s now. A database that hangs is therefore noticed
after about 90 seconds, and one that starts is reachable by name only after its first
check, about 30 seconds in. Keep new health checks at 30s or slower.

#### Related: promtail positions-file growth

A runner crash loop is amplified by promtail. Its config uses `docker_sd_configs`, and
promtail never garbage-collects the `cursor-*` entries in `positions.yaml` — each
crashed start mints a permanent one. The whole file is rewritten every 10s, so write
volume and CPU grow with it (it reached 5.2 MB / 59,512 entries, ~524 KB/s of pure
bookkeeping and 465 GB written). It regrows slowly on its own through normal container
recreation. To reset:

```bash
docker service scale observability_observability-promtail=0
docker run --rm -v observability_promtail-positions:/p alpine rm -f /p/positions.yaml /p/.positions.yaml*
docker service scale observability_observability-promtail=1
```

Expect a brief burst of `entry too far behind` 400s from Loki afterwards — dropping the
cursors makes targets replay from the start of their logs, and Loki's `reject_old_samples`
window discards the old entries rather than duplicating them. It self-limits in seconds.

---

## Remote Access Summary

| Access Method | URL                             | Notes                        |
|---------------|---------------------------------|------------------------------|
| SSH           | `ssh ssh.setiady.com`           | Via cloudflared ProxyCommand |
| Portainer     | `https://portainer.setiady.com` | Stack management             |
| Gitea         | `https://gitea.setiady.com`     | Git + registry               |
| Glances       | `https://glances.setiady.com`   | System monitoring            |
| Mailpit       | `https://mailpit.setiady.com`   | Shared dev mail UI (Access)  |
| n8n           | `https://n8n.setiady.com`       | Workflow automation          |
| lajula.app    | `https://lajula.app`            | lajula.app web service       |
| Grafana       | `https://grafana.setiady.com`   | Dashboards, logs and alerts  |

**Laptop SSH config (`~/.ssh/config`):**
```
Host ssh.setiady.com
  ProxyCommand cloudflared access ssh --hostname ssh.setiady.com
  User dennysetiady
```

---

### 9. Observability (`docker-compose.observability.yaml`)

Metrics, uptime checks, logs, dashboards and alerts for every project. The settings, dashboards and alerts are files in [`observability/`](observability/); its [README](observability/README.md) explains the first deploy, how alerts reach you and how to change something.

#### Services

| Container                        | Image                                | Role | Port (host) | Memory | CPU |
|----------------------------------|--------------------------------------|------|-------------|--------|-----|
| `observability-prometheus`       | `prom/prometheus:v3.17.0`            | Stores metrics, 30 days or 10 GB | — | 768 MB | 1.0 |
| `observability-node-exporter`    | `prom/node-exporter:v1.13.1`         | Host: processor, memory, disk, temperature | — | 64 MB | 0.25 |
| `observability-cadvisor`         | `ghcr.io/google/cadvisor:v0.62.0`    | Every container | — | 256 MB | 0.5 |
| `observability-blackbox`         | `prom/blackbox-exporter:v0.30.0`     | Opens every page once a minute | — | 64 MB | 0.25 |
| `observability-loki`             | `grafana/loki:3.0.0`                 | Stores logs, 30 days | — | 512 MB | 1.0 |
| `observability-promtail`         | `grafana/promtail:3.0.0`             | Container logs | — | 256 MB | 0.5 |
| `observability-promtail-journal` | `grafana/promtail:3.0.0`             | Host logs: cloudflared, SSH, Docker, kernel, runner watchdog | — | 128 MB | 0.25 |
| `observability-grafana`          | `grafana/grafana:11.0.0`             | Dashboards and alerts | 9001 | 512 MB | 1.0 |

Prometheus, blackbox and Grafana are on `shared-network` as well as `observability-internal`.
Blackbox and Grafana look up public addresses with Cloudflare's DNS (`1.1.1.1`), because the
internet provider's DNS drops lookups when all the page checks run at once.

The database, Redis and queue numbers come from the stacks they belong to: `<stack>-postgres-exporter`, `<stack>-redis-exporter` (64 MB each, no host port) and Asynqmon's `/metrics`. They use the variables the stack already has.

Cloudflare route: `grafana.setiady.com` → `127.0.0.1:9001`

#### Key Env Vars

| Variable                 | Example Value | Notes                    |
|--------------------------|---------------|--------------------------|
| `GRAFANA_ADMIN_PASSWORD` | *(secret)*    | Set in Portainer         |
| `TELEGRAM_BOT_TOKEN`     | *(secret)*    | From `@BotFather`        |
| `TELEGRAM_CHAT_ID`       | `123456789`   | Where alerts are sent    |
| `HEALTHCHECKS_PING_URL`  | `https://hc-ping.com/…` | Gets a ping about every 6 minutes; healthchecks.io warns when they stop |

#### Useful Queries (Grafana → Explore → Loki)

```
# One project, or one service
{project="sugarradar-production"}
{project="sugarradar-production", service="sugarradar-production-sucrose"}

# Errors only, everywhere
{level=~"error|fatal"}

# Trace a request
{project="sugarradar-staging"} | json | trace_id="<uuid>"

# Slow operations
{project=~"sugarradar-.+"} | json | duration_ms > 1000

# The Cloudflare Tunnel
{project="host", service="cloudflared"}
```

---

### 11. Beszel (`docker-compose.beszel.yaml`)

Lightweight host + Docker monitoring — the glances replacement. The **hub** (web UI + DB) runs as a Swarm stack; the **agent** (collector) runs as a standalone container because it needs host networking + docker.sock, which Swarm strips (like glances / gh-runner).

#### Services

| Container      | Image                         | Network(s)       | Port (host)  | Deploy                   |
|----------------|-------------------------------|------------------|--------------|--------------------------|
| `beszel`       | `henrygd/beszel:0.21.2`       | `shared-network` | 9002         | Swarm stack              |
| `beszel-agent` | `henrygd/beszel-agent:0.18.7` | host networking  | 45876 (host) | Standalone `docker run`  |

#### Resource Limits

| Container      | Memory | CPU |
|----------------|--------|-----|
| `beszel`       | 256 MB | 0.5 |
| `beszel-agent` | 128 MB | —   |

**Leave the time range at 1 hour or longer.** The "1 minute" view asks Docker about every
container once a second. On 2026-12-28 that took the NUC from about 60 °C to peaks of 101 °C.

Cloudflare route: `beszel.setiady.com` → `127.0.0.1:9002`

#### Setup

1. Deploy the `beszel` hub stack (Portainer).
2. Open `https://beszel.setiady.com`, create the admin account, click **Add System**, copy the public key.
3. On the host, run the agent (see the commented `docker run` block in `docker-compose.beszel.yaml`) with that `KEY`.
4. In the hub, add the system with host `host.docker.internal`, port `45876`. The hub reaches the agent via a `host-gateway` entry.

The agent reports host CPU / mem / disk / network **and sensors** — including the NUC's CPU temperature and fan RPM.

---

### 12. MataJaga Staging (`docker-compose.matajaga-staging.yaml`)

CCTV analytics. The cameras and the connector are a separate stack, [MataJaga Site](#13-matajaga-site-docker-composematajaga-siteyaml). Images come from the MataJaga repo: `make push-images VERSION=x.y.z`.

#### Services

| Container                       | Image (`localhost:3000/kodekudotapp/matajaga/…`) | Network(s)                                    | Port (host) | Memory | CPU |
|---------------------------------|-------------------------------------|-----------------------------------------------|-------------|--------|-----|
| `matajaga-staging-api`          | `api:0.0.7`                         | `shared-network`, `matajaga-staging-internal` | 8300        | 512 MB | 2.0 |
| `matajaga-staging-worker`       | `api-worker:0.0.7`                  | `shared-network`, `matajaga-staging-internal` | —           | 512 MB | 2.0 |
| `matajaga-staging-scheduler`    | `api-scheduler:0.0.7`               | `shared-network`, `matajaga-staging-internal` | —           | 256 MB | 1.0 |
| `matajaga-staging-web`          | `web:0.0.7`                         | `shared-network`, `matajaga-staging-internal` | 8301        | 256 MB | 0.5 |
| `matajaga-staging-vision`       | `vision:0.0.7`                      | `matajaga-staging-internal`                   | —           | 2 GB   | 6.0 |
| `matajaga-staging-storage-init` | `storage-init:0.0.2` (runs once)    | `matajaga-staging-internal`                   | —           | 256 MB | 0.5 |
| `matajaga-staging-storage`      | `rustfs/rustfs:1.1.0`               | `shared-network`, `matajaga-staging-internal` | 8304        | 1 GB   | 2.0 |
| `matajaga-staging-postgres`     | `postgres:18-alpine`                | `matajaga-staging-internal`                   | —           | 512 MB | 1.0 |
| `matajaga-staging-redis`        | `redis:8.8-alpine`                  | `matajaga-staging-internal`                   | —           | 256 MB | 0.5 |
| `matajaga-staging-dbgate`       | `dbgate/dbgate:7.1.9`               | `shared-network`, `matajaga-staging-internal` | 8302        | 256 MB | 0.5 |
| `matajaga-staging-asynqmon`     | `hibiken/asynqmon:0.7.2`            | `shared-network`, `matajaga-staging-internal` | 8303        | 128 MB | 0.5 |
| `matajaga-staging-postgres-exporter`, `matajaga-staging-redis-exporter` | see [Observability](#9-observability-docker-composeobservabilityyaml) | `shared-network`, `matajaga-staging-internal` | — | 64 MB each | 0.25 |

`matajaga-staging-vision` suggests zones when a new camera connects. It sends two pictures of that camera to a model on OpenRouter, about $0.02 per camera, allowing only providers that keep nothing. Without `MATAJAGA_STAGING_ZONE_MODEL_KEY`, or with no credit left, cameras open without suggestions.

#### Cloudflare Routes

Declared in `cloudflare/routes.yaml`. The API and storage must stay without Access: the connector at a store cannot pass a browser login.

| Hostname                               | URL              | Service       |
|----------------------------------------|------------------|---------------|
| `matajaga-staging.kodeku.app`         | `127.0.0.1:8301` | web           |
| `matajaga-staging-api.kodeku.app`     | `127.0.0.1:8300` | API           |
| `matajaga-staging-storage.kodeku.app` | `127.0.0.1:8304` | video storage |
| `matajaga-staging-dbgate.kodeku.app`  | `127.0.0.1:8302` | dbgate (own login) |
| `matajaga-staging-asynqmon.kodeku.app` | `127.0.0.1:8303` | asynqmon (Access) |

asynqmon has no login of its own, so its route must keep `access: true`.

#### Key Env Vars

| Variable | Example Value | Notes |
|----------|---------------|-------|
| `MATAJAGA_STAGING_WEB_URL`, `MATAJAGA_STAGING_API_URL`, `MATAJAGA_STAGING_STORAGE_URL` | the web, API and storage hostnames above, with `https://` | No slash at the end |
| `MATAJAGA_STAGING_POSTGRES_USER`, `MATAJAGA_STAGING_POSTGRES_PASSWORD`, `MATAJAGA_STAGING_POSTGRES_DB` | `matajaga` | |
| `MATAJAGA_STAGING_JWT_SECRET`, `MATAJAGA_STAGING_VISION_WORKER_TOKEN` | *(random, 64 characters)* | |
| `MATAJAGA_STAGING_STORAGE_ACCESS_KEY`, `MATAJAGA_STAGING_STORAGE_SECRET_KEY` | *(random)* | |
| `MATAJAGA_STAGING_DBGATE_LOGIN`, `MATAJAGA_STAGING_DBGATE_PASSWORD` | | The only login on the public dbgate page, so use a long random password |
| `MATAJAGA_STAGING_ZONE_MODEL_KEY` | *(OpenRouter API key)* | Optional. Give the key a spending limit on OpenRouter |
| `MATAJAGA_STAGING_FOOTAGE_RETENTION` | `6h` | About 28 GB per camera per day, so 6 hours of two cameras is about 14 GB |

#### First Start

1. Deploy the stack and apply the Cloudflare routes.
2. Open the web app and sign up. The code arrives in Mailpit.
3. Create a store and add a connector on **Cameras and CCTV**. Its code goes into the site stack below.

---

### 13. MataJaga Site (`docker-compose.matajaga-site.yaml`)

Pretend stores, managed on a page: add a connector with a pairing code, add cameras, upload videos. Each connector is the real program and reaches MataJaga only through the public addresses, like a customer's site would.

| Container                 | Image (`localhost:3000/kodekudotapp/matajaga/…`) | Network         | Port (host) | Memory | CPU |
|---------------------------|--------------------------------------------------|-----------------|-------------|--------|-----|
| `matajaga-site-connector` | `fake-cctv:0.0.5`                                | `matajaga-site` | 8305        | 2 GB   | 3.0 |

Cloudflare route: `matajaga-cctv.kodeku.app` → `127.0.0.1:8305`, with Access. The page has no login of its own.

| Variable                 | Example Value                              | Notes |
|--------------------------|--------------------------------------------|-------|
| `MATAJAGA_SITE_API_URL`  | `https://matajaga-staging-api.kodeku.app` | No slash at the end |
| `MATAJAGA_SITE_APP_URL`  | `https://matajaga-staging.kodeku.app`     | Optional, for the "Open MataJaga" button |
| `MATAJAGA_SITE_REGISTRY` | `gitea.setiady.com`                        | Only when the site runs on another machine |

The video leaves through the internet connection and comes back in: about 2.5 to 4 Mbps up and down per camera, all day. Turn connectors off on the page, or stop this stack, when you are not testing.

---

## Stack Deployment Order

When setting up from scratch, deploy in this order:

1. Initialize Docker Swarm: `docker swarm init`
2. Create shared-network: `docker network create --driver overlay --attachable shared-network`
3. Deploy **portainer** → connect to shared-network
4. Deploy **gitea** (registry needed for custom images)
5. Deploy **mailpit**
6. Deploy **glances** (standalone `docker run`)
7. Deploy **lajula.app**
8. Deploy **n8n**
9. Deploy **sugarradar-staging**
10. Deploy **sugarradar-production**
11. Deploy **sugarradar-gh-runner** (standalone `docker compose up -d` — not a Swarm stack)
12. Deploy **beszel** (hub as Swarm stack; agent as standalone `docker run` — not a Swarm stack)
13. Deploy **matajaga-staging**, then **matajaga-site**
14. Deploy **observability** last: it checks that everything above runs (see [`observability/README.md`](observability/README.md))
