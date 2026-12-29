# Homelab Resources

What runs on the NUC and how much each service uses. Networks, images, routes and settings are in [`INFRASTRUCTURE.md`](INFRASTRUCTURE.md).

**Last full measurement:** 29 December 2026, average over 00:20–06:20 WIB. This was a quiet night: the GitHub runner and the fake cameras were idle, and the apps had little to do. Expect more when they are in use.

**Update this file whenever a service is added, changed or removed.** See [How to update this](#how-to-update-this).

## The NUC

| | Total | Used | Free |
|---|---|---|---|
| CPU | 22 threads (Intel Core Ultra 7 155H) | 0.86% of the whole CPU, about 19% of one core | about 99% |
| Memory | 30.7 GiB, plus 8 GiB swap | 3.4 GiB on average, 4.6 GiB at most in the 24 hours before; swap unused | about 27 GiB |
| Disk | 1.8 TiB (one 2 TB SSD) | 68 GiB (4%) | 1.7 TiB |

| Temperature | Median | Average | Highest |
|---|---|---|---|
| CPU | 61 °C | 62 °C | 75 °C |
| SSD | — | 46 °C | — |

About 60 °C is normal for this NUC, and the CPU's limit is 110 °C. Readings come once a minute, so peaks of a second or two are missed.

**Heat runs out first**, well before CPU, memory or disk. Small, frequent bursts of work heat the NUC even while average CPU stays under 1%.

## Usage by stack

- **CPU** is in % of one core. The whole NUC is 2,200%.
- **Memory** is the working set: what a container needs, without file cache it can give back. In MiB.
- **Limits** are the memory limits added together, in GiB. A limit is a ceiling, not memory set aside.

| Stack | Containers | CPU | Memory | Limits |
|---|---|---|---|---|
| Observability | 8 | 3.58 | 473 | 2.50 |
| MataJaga Staging | 12 | 1.59 | 595 | 5.75 |
| SugarRadar Production | 11 | 1.05 | 168 | 3.00 |
| SugarRadar Staging | 10 | 1.05 | 181 | 2.75 |
| n8n | 3 | 1.04 | 569 | 1.56 |
| Gitea | 3 | 0.32 | 210 | 1.56 |
| Mailpit | 1 | 0.19 | 30 | none |
| Portainer | 2 | 0.16 | 196 | none |
| Beszel | 2 | 0.05 | 56 | 0.38 |
| SugarRadar GitHub Runner | 1 | 0.02 | 164 | 16.00 |
| lajula.app | 1 | <0.01 | 26 | none |
| MataJaga Site | 1 | <0.01 | 37 | 2.00 |
| **Total** | **55** | **9.05** | **2704** | **35.50** |

- The containers do half to two thirds of the CPU work on the NUC, depending on which counter you compare with. The rest is Docker itself, the tunnel and the system.
- The limits add up to more than the NUC's memory, because the GitHub runner alone may use 16 GiB. Without the runner they are 19.5 GiB.
- Mailpit, both Portainer containers and lajula.app run without a limit.

## Usage by service

**Peak** is the highest memory in the 24 hours up to 06:20 on 29 December (measuring began at 07:30 the day before). It includes changes made to the monitoring that day, so the Observability peaks are higher than normal. "Internal" ports are reachable only from other containers. Sizes in brackets are the only volume sizes that could be read.

### SugarRadar Production

Project label in Prometheus: `sugarradar-production`

| Service | For | Port | CPU | Memory | Peak | Limit | Volumes |
|---|---|---|---|---|---|---|---|
| `sugarradar-production-sucrose` | API | 8100 | 0.01 | 6 | 9 | 512 MiB | — |
| `sugarradar-production-sucrose-worker` | Background jobs | — | 0.11 | 7 | 10 | 512 MiB | — |
| `sugarradar-production-sucrose-scheduler` | Starts timed jobs | — | 0.01 | 10 | 12 | 256 MiB | — |
| `sugarradar-production-glucose` | Website | 8101 | <0.01 | 26 | 26 | 256 MiB | — |
| `sugarradar-production-postgres` | Database | internal 5432 | 0.14 | 23 | 33 | 512 MiB | `sugarradar-production-postgres-data` (database 10 MB) |
| `sugarradar-production-redis` | Job queue and cache | internal 6379 | 0.72 | 6 | 17 | 256 MiB | `sugarradar-production-redis-data` |
| `sugarradar-production-pg-backup` | Daily database backup | — | 0.01 | 16 | 16 | 256 MiB | `sugarradar-production-pg-backups` |
| `sugarradar-production-dbgate` | Database admin page | 8102 | <0.01 | 36 | 97 | 256 MiB | — |
| `sugarradar-production-asynqmon` | Job queue page | 8103 | 0.01 | 20 | 23 | 128 MiB | — |
| `sugarradar-production-postgres-exporter` | Database numbers for Prometheus | internal 9187 | 0.02 | 9 | 10 | 64 MiB | — |
| `sugarradar-production-redis-exporter` | Redis numbers for Prometheus | internal 9121 | 0.03 | 8 | 10 | 64 MiB | — |

### SugarRadar Staging

Project label in Prometheus: `sugarradar-staging`

| Service | For | Port | CPU | Memory | Peak | Limit | Volumes |
|---|---|---|---|---|---|---|---|
| `sugarradar-staging-sucrose` | API | 8000 | 0.01 | 7 | 7 | 512 MiB | — |
| `sugarradar-staging-sucrose-worker` | Background jobs | — | 0.11 | 7 | 9 | 512 MiB | — |
| `sugarradar-staging-sucrose-scheduler` | Starts timed jobs | — | 0.01 | 4 | 11 | 256 MiB | — |
| `sugarradar-staging-glucose` | Website | 8001 | <0.01 | 18 | 26 | 256 MiB | — |
| `sugarradar-staging-postgres` | Database | internal 5432 | 0.14 | 23 | 59 | 512 MiB | `sugarradar-staging-postgres-data` (database 10 MB) |
| `sugarradar-staging-redis` | Job queue and cache | internal 6379 | 0.72 | 6 | 7 | 256 MiB | `sugarradar-staging-redis-data` |
| `sugarradar-staging-dbgate` | Database admin page | 8002 | <0.01 | 89 | 90 | 256 MiB | — |
| `sugarradar-staging-asynqmon` | Job queue page | 8003 | 0.01 | 10 | 15 | 128 MiB | — |
| `sugarradar-staging-postgres-exporter` | Database numbers for Prometheus | internal 9187 | 0.02 | 9 | 10 | 64 MiB | — |
| `sugarradar-staging-redis-exporter` | Redis numbers for Prometheus | internal 9121 | 0.03 | 8 | 10 | 64 MiB | — |

### MataJaga Staging

Project label in Prometheus: `matajaga-staging`

| Service | For | Port | CPU | Memory | Peak | Limit | Volumes |
|---|---|---|---|---|---|---|---|
| `matajaga-staging-api` | API | 8300 | 0.25 | 8 | 14 | 512 MiB | — |
| `matajaga-staging-worker` | Background jobs | — | 0.12 | 6 | 12 | 512 MiB | — |
| `matajaga-staging-scheduler` | Starts timed jobs | — | 0.01 | 4 | 22 | 256 MiB | — |
| `matajaga-staging-web` | Website | 8301 | 0.06 | 18 | 24 | 256 MiB | — |
| `matajaga-staging-vision` | Analyses camera video | — | 0.28 | 192 | 831 | 2 GiB | `matajaga-staging-vision-models` |
| `matajaga-staging-storage` | Video storage (S3) | 8304 | 0.14 | 228 | 229 | 1 GiB | `matajaga-staging-storage-data` (grows with cameras, see [Disk](#disk)) |
| `matajaga-staging-postgres` | Database | internal 5432 | 0.35 | 41 | 67 | 512 MiB | `matajaga-staging-postgres-data` (database 13 MB) |
| `matajaga-staging-redis` | Job queue and cache | internal 6379 | 0.32 | 7 | 33 | 256 MiB | `matajaga-staging-redis-data` |
| `matajaga-staging-dbgate` | Database admin page | 8302 | <0.01 | 40 | 46 | 256 MiB | — |
| `matajaga-staging-asynqmon` | Job queue page | 8303 | 0.01 | 10 | 14 | 128 MiB | — |
| `matajaga-staging-postgres-exporter` | Database numbers for Prometheus | internal 9187 | 0.02 | 22 | 24 | 64 MiB | — |
| `matajaga-staging-redis-exporter` | Redis numbers for Prometheus | internal 9121 | 0.03 | 18 | 19 | 64 MiB | — |

### MataJaga Site

Project label in Prometheus: `matajaga-site`

| Service | For | Port | CPU | Memory | Peak | Limit | Volumes |
|---|---|---|---|---|---|---|---|
| `matajaga-site-connector` | Fake cameras and connectors for testing | 8305 | <0.01 | 37 | 37 | 2 GiB | `matajaga-site-connector-data`, `matajaga-site-videos` |

### Observability

Project label in Prometheus: `observability`

| Service | For | Port | CPU | Memory | Peak | Limit | Volumes |
|---|---|---|---|---|---|---|---|
| `observability-loki` | Stores logs, 30 days | internal 3100 | 0.84 | 109 | 224 | 512 MiB | `loki-data` |
| `observability-promtail` | Collects container logs | internal 9080 | 0.67 | 59 | 126 | 256 MiB | `promtail-positions` |
| `observability-promtail-journal` | Collects host logs | internal 9080 | 0.45 | 28 | 106 | 128 MiB | `promtail-positions` |
| `observability-grafana` | Dashboards and alerts | 9001 | 0.53 | 85 | 203 | 512 MiB | `grafana-data` |
| `observability-prometheus` | Stores measurements, 30 days or 10 GB | internal 9090 | 0.41 | 117 | 281 | 768 MiB | `prometheus-data` (61 MB after one day) |
| `observability-cadvisor` | Measures containers | internal 8080 | 0.35 | 32 | 256 | 256 MiB | — |
| `observability-blackbox` | Checks that pages open | internal 9115 | 0.31 | 17 | 39 | 64 MiB | — |
| `observability-node-exporter` | Measures the host | internal 9100 | 0.03 | 26 | 28 | 64 MiB | — |

### n8n

Project label in Prometheus: `n8n`

| Service | For | Port | CPU | Memory | Peak | Limit | Volumes |
|---|---|---|---|---|---|---|---|
| `n8n` | Workflow automation | 4000 | 0.44 | 512 | 668 | 1 GiB | `n8n-data` |
| `n8n-postgres` | Database | internal 5432 | 0.54 | 44 | 57 | 512 MiB | `n8n-postgres-data` (database 34 MB) |
| `n8n-postgres-exporter` | Database numbers for Prometheus | internal 9187 | 0.05 | 13 | 17 | 64 MiB | — |

### Gitea

Project label in Prometheus: `gitea`

| Service | For | Port | CPU | Memory | Peak | Limit | Volumes |
|---|---|---|---|---|---|---|---|
| `gitea` | Git server and container registry | 3000, SSH 2222 | 0.10 | 167 | 196 | 1 GiB | `gitea_data` (holds every pushed image) |
| `gitea-db` | Database | internal 5432 | 0.18 | 31 | 38 | 512 MiB | `gitea_db_data` (database 22 MB) |
| `gitea-postgres-exporter` | Database numbers for Prometheus | internal 9187 | 0.04 | 12 | 14 | 64 MiB | — |

### Mailpit

Project label in Prometheus: `mailpit`

| Service | For | Port | CPU | Memory | Peak | Limit | Volumes |
|---|---|---|---|---|---|---|---|
| `mailpit` | Catches test mail | 3025, SMTP 1025 | 0.19 | 30 | 46 | none | `mailpit-data` |

### Portainer

Project label in Prometheus: `portainer`

| Service | For | Port | CPU | Memory | Peak | Limit | Volumes |
|---|---|---|---|---|---|---|---|
| `portainer` | Manages the stacks | 9443 | 0.04 | 115 | 134 | none | `portainer_portainer_data` |
| `agent` | Portainer's helper on the host | — | 0.12 | 81 | 90 | none | — |

### lajula.app

Project label in Prometheus: `lajuladotapp`

| Service | For | Port | CPU | Memory | Peak | Limit | Volumes |
|---|---|---|---|---|---|---|---|
| `app` | Website | 8200 | <0.01 | 26 | 27 | none | — |

### Beszel

Project label in Prometheus: `beszel, beszel-agent`

| Service | For | Port | CPU | Memory | Peak | Limit | Volumes |
|---|---|---|---|---|---|---|---|
| `beszel` | Host monitoring page | 9002 | 0.02 | 38 | 52 | 256 MiB | `beszel-data` |
| `beszel-agent` | Measures the host for Beszel (standalone) | see [differences](#repository-and-nuc-differences) | 0.03 | 18 | 20 | 128 MiB | — |

### SugarRadar GitHub Runner

Project label in Prometheus: `sugarradar-gh-runner`

| Service | For | Port | CPU | Memory | Peak | Limit | Volumes |
|---|---|---|---|---|---|---|---|
| `sugarradar-gh-runner` | Runs GitHub Actions jobs (standalone) | — | 0.02 | 164 | 165 | 16 GiB | `sugarradar-gh-runner-work` |

### Not listed above

- `matajaga-staging-storage-init` runs once per deploy and then stops.
- `cloudflared` (the Cloudflare Tunnel) is a system service on the NUC, not a container. It used about 45 MiB at 07:12.

## Disk

| What | Size |
|---|---|
| Swap file | 8 GiB |
| System logs (`/var/log`), of which the journal is 4.0 GiB | 4.4 GiB |
| Installed programs (`/usr`) | 3.0 GiB |
| Everything else, mostly Docker images and volumes | about 52 GiB, by subtraction |

Usage grew by about 2 GB in the 22 hours before the measurement. Several stacks were deployed that day, so this is not a normal rate.

What can grow:

- **MataJaga video:** about 28 GB per camera per day. With the 6-hour retention, two cameras need about 14 GB.
- **Gitea:** every image version pushed to the registry stays until it is deleted.
- **Prometheus and Loki:** both keep 30 days. Prometheus also stops at 10 GB; Loki has no size limit.

## Repository and NUC differences

Checked on 29 December 2026. All 55 running containers are in the repository, and every service in the repository that should be running is running. These details differ:

| What | Repository | NUC |
|---|---|---|
| Mailpit memory limit | 128 MB | None. The running container has no limit |
| Portainer port 9443 | Only from the NUC itself (`127.0.0.1`) | Open on all addresses, so probably reachable from the home network. Swarm ignores the `127.0.0.1` part |
| Beszel agent port 45876 | The hub connects to the agent on it | Nothing listens on it, yet Beszel had readings from 03:40 that day. The agent probably connects to the hub instead |
| Glances | Described in `INFRASTRUCTURE.md`, with a public address | Not running. Beszel replaced it |
| SugarRadar image version | 0.0.8 in the stack files, 0.0.1 in `INFRASTRUCTURE.md` | Not checked |
| Ollama for MataJaga | Removed in 0.0.7 | Not running. Its volume (a model of about 6 GB) may still be on the disk |

## Before adding a service

There is room for many small services. Check these first:

1. **Memory:** keep at least 16 GiB available, so that a GitHub job can use its full limit. About 27 GiB is available now, which leaves about 11 GiB for new services.
2. **Always set a memory and a CPU limit** in the stack file. Start at about twice the expected peak.
3. **Heat:** avoid anything that wakes up every few seconds. Use health checks of 30 s or slower, and avoid short polling loops. MataJaga Staging uses only 1.6% of one core but adds about 2 °C.
4. **Disk:** decide how long data is kept, and set that limit from the start.
5. **Port:** take the next free one from the ranges in [`CLAUDE.md`](CLAUDE.md#port-range-scheme).
6. **Afterwards:** compare the CPU temperature with the median above. If it is more than 3 °C higher after a quiet hour, find out why before adding more.

## How to update this

**When a service is added, changed or removed,** do this in the same pull request:

1. Add, change or remove its row, and correct its stack's row and the totals.
2. For a new service, write "not measured yet" for CPU and memory.
3. After it has run for a day, fill in the numbers with the queries below. Write the date next to a row measured on another day than the rest.
4. Update [the differences](#repository-and-nuc-differences) if one was solved or a new one appeared.

**Every few months, or after a big change,** measure everything again and change the date at the top.

Run the queries once each in Grafana (Explore → Prometheus, type "Instant"), with the end time set to the end of the period. Choose 6 hours in which nothing was deployed: a container that was replaced in that time is counted twice in the memory average.

```promql
# CPU per service, in % of one core
sort_desc(sum by (project, service) (rate(container_cpu_usage_seconds_total{project!=""}[6h])) * 100)

# Memory per service, average in MiB
sum by (project, service) (avg_over_time(container_memory_working_set_bytes{project!=""}[6h])) / 1048576

# Memory per service, highest in 24 hours, in MiB
max by (project, service) (max_over_time(container_memory_working_set_bytes{project!=""}[24h])) / 1048576

# Memory limit per service, in MiB (0 means no limit)
max by (project, service) (container_spec_memory_limit_bytes{project!=""}) / 1048576

# Which containers run now
count by (project, service) (container_last_seen{project!=""})

# The NUC: CPU in %, memory used in GiB, disk used in bytes
100 * (1 - avg(rate(node_cpu_seconds_total{mode="idle"}[6h])))
(avg(node_memory_MemTotal_bytes) - avg(avg_over_time(node_memory_MemAvailable_bytes[6h]))) / 1073741824
node_filesystem_size_bytes{mountpoint="/"} - node_filesystem_free_bytes{mountpoint="/"}

# CPU temperature, median (use max_over_time or avg_over_time for the others)
quantile_over_time(0.5, node_hwmon_temp_celsius{chip="platform_coretemp_0", sensor="temp1"}[6h])

# Database sizes, and Prometheus' own data, in bytes
pg_database_size_bytes
prometheus_tsdb_storage_blocks_bytes
prometheus_tsdb_wal_storage_size_bytes
```

Volume and image sizes are not in Prometheus. An administrator can read them on the NUC. Run this once, not in a loop, because it scans every volume:

```bash
docker system df -v
```

Measuring heats the NUC too. Do not leave `docker stats` running, and do not keep Beszel's 1-minute view open.
