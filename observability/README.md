# Observability

Metrics, uptime checks, logs, dashboards and alerts for every project on the homelab. The stack is [`docker-compose.observability.yaml`](../docker-compose.observability.yaml); this folder holds its settings. **These files are the only copy**: dashboards and alerts are read-only in Grafana.

| Folder | What it decides |
|---|---|
| `prometheus/prometheus.yaml` | What is measured, and which pages are opened every minute |
| `prometheus/inventory.yaml` | Which services must always run, and how urgent it is when one stops |
| `blackbox/` | What counts as a working page |
| `loki/`, `promtail/` | Log storage, and where the logs come from (containers, and the host's journal) |
| `grafana/dashboards/` | The dashboards |
| `grafana/alerting/` | `rules-*.yaml` (when), `policies.yaml` (where and how often), `contact-points.yaml`, `templates.yaml` (the message) |
| `scripts/check.py` | Finds mistakes: run it before every commit |

## How alerts reach you

- **Urgent** (🔴): Telegram with sound, within a minute; repeated every 4 hours.
- **Normal** (🟡): Telegram without sound, grouped, at most every 3 hours; repeated every day.
- **Heartbeat**: Grafana pings healthchecks.io about every 6 minutes. When the pings stop, healthchecks.io sends the message. This is the only alert that works when the host, its internet connection, Grafana or Prometheus is down.

## First deploy

1. **Telegram.** Talk to `@BotFather`, send `/newbot`, keep the token. Send any message to your new bot, open `https://api.telegram.org/bot<token>/getUpdates` and copy `chat.id`. A group works too; its id starts with `-`.
2. **healthchecks.io.** Create a check with period 10 minutes and grace 5 minutes. Connect its own notification (email, or its Telegram integration). Copy the ping address.
3. **On the host**, check that these exist:

   ```bash
   ls -d /var/log/journal /run/containerd/containerd.sock /var/run/docker.sock
   ```

   Without `/var/log/journal`, run `sudo mkdir -p /var/log/journal && sudo systemctl restart systemd-journald`. Until then only the host logs are missing.
4. **The app stacks first**: update `sugarradar-staging`, `matajaga-staging`, `gitea`, `n8n`, then `sugarradar-production` in Portainer. Each gets small exporters for its database and Redis, and Asynqmon restarts with queue numbers turned on. No new variables. Apps and databases do not restart as long as the stack in Portainer matches this repo.
5. **Then `observability`**, with the Repository method, because it needs the files in this folder. Set `GRAFANA_ADMIN_PASSWORD`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` and `HEALTHCHECKS_PING_URL`.
   - If the stack was made with the web editor, delete it and create it again under the **same name**. The volumes stay, and with them the logs and Grafana's data. Do not remove volumes.
   - The old `observability_*` configs in Portainer without a hash at the end are no longer used.
6. **Test it**: in Grafana, Alerting, Contact points, `telegram-urgent`, View, Test. healthchecks.io must show a ping within a few minutes.

To go back: deploy the previous commit. The old Portainer configs must still be there for that, so delete them only when all is well.

## Changing something

| To | Edit |
|---|---|
| Add a page | `cloudflare/routes.yaml`, then the `public` or `access` job in `prometheus.yaml` |
| Add a service to a stack | the compose file, then `inventory.yaml` |
| Change a limit | the rule in `grafana/alerting/rules-*.yaml` |
| Change a dashboard | try it in Grafana, then Share, Export, and save the JSON over the file (keep `uid`) |

Then run:

```bash
./observability/scripts/check.py --fix
```

Swarm cannot change a config that exists, so every config name ends in a hash of its file. `--fix` updates those names in the compose file. A deploy without it fails with "only updates to Labels are allowed".

## Good to know

- Logs have the labels `project` and `service`, the same as the metrics, for example `{project="sugarradar-production", service="sugarradar-production-sucrose"}`. Lines from before this change only have `container`.
- A page that is down "from the internet" but up "inside" on the overview means the connection, the tunnel or Cloudflare is the problem.
- During a deploy an alert may fire for a service that is gone for more than 4 minutes. To avoid it, add a silence first.
- For pages behind Cloudflare Access, Cloudflare answers before the app does. The check proves that the login is there, not that the app runs; `inventory.yaml` covers that.
- `matajaga-site` may be stopped at any time, so it is not in the inventory.
- History: metrics 30 days or 10 GB, logs 30 days.
