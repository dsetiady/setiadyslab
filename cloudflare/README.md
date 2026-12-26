# Cloudflare Tunnel as code

Everything the outside world can reach is declared in [`routes.yaml`](routes.yaml). OpenTofu turns each route into:

```
https://<hostname>                       cloudflare_dns_record (proxied CNAME -> <tunnel>.cfargotunnel.com)
  -> Cloudflare Access (if access: true)  cloudflare_zero_trust_access_application + shared "owners" policy
  -> tunnel ingress rule                  cloudflare_zero_trust_tunnel_cloudflared_config
  -> cloudflared (systemd on the NUC)     unchanged: still `tunnel run --token ...`
  -> 127.0.0.1:<port>                     host-published port from the stack's compose file
```

The tunnel is **remotely managed**: cloudflared gets its ingress from Cloudflare, so an apply takes effect within seconds with no restart on the host. Once this is applied, **don't edit Public Hostnames in the dashboard**. The next apply reverts any change made there.

## Adding / changing a route

1. Publish the service's port in its compose file (pick from the port range in `CLAUDE.md`).
2. Add the route to `routes.yaml`. Set `access: true` unless the app has its own login.
3. `tofu plan` → `tofu apply`.
4. `./scripts/check-routes.py`

## Checking what's exposed

```bash
./scripts/check-routes.py
```

This needs no token. For every route it checks that the live tunnel config matches `routes.yaml`, that the origin answers on the host, and that the public URL works, with Access-protected routes required to redirect to the Access login. It also flags hostnames that are live but missing from `routes.yaml`. A non-zero exit means something failed.

## Setup (one time)

Install [OpenTofu](https://opentofu.org/docs/intro/install/) ≥ 1.7. Terraform ≥ 1.7 also works, but the committed lock file is for OpenTofu's registry.

Create an API token (**My Profile → API Tokens → Create custom token**) with:

| Scope   | Permission                          |
|---------|-------------------------------------|
| Account | Cloudflare Tunnel: Edit             |
| Account | Access: Apps and Policies: Edit     |
| Zone    | DNS: Edit (setiady.com, sugarradar.com, lajula.app, kodeku.app) |
| Zone    | Zone: Read (same zones)             |

```bash
cd cloudflare
export CLOUDFLARE_API_TOKEN=...            # keep it in ~/secrets, not here

cp terraform.tfvars.example terraform.tfvars
./scripts/generate-imports.py              # prints account_id / tunnel_id for terraform.tfvars,
                                           # writes dns_record_imports.auto.tfvars.json
tofu init
tofu plan     # expect: N DNS imports (+ comment/proxied tweaks), 1 tunnel config update,
              #         1 Access policy + one Access app per `access: true` route
tofu apply
rm dns_record_imports.auto.tfvars.json     # imports are in state now
./scripts/check-routes.py
```

If the first apply fails partway, the tunnel config may already be updated while the DNS records aren't. Rerun `tofu apply`: it's safe to repeat.

## State

State is local (`terraform.tfstate`, gitignored) and holds no secrets beyond resource IDs. If it's lost, rerun `generate-imports.py` and apply again to re-adopt the DNS records. The tunnel config and Access resources are recreated or overwritten in place.
