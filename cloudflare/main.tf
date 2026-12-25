locals {
  spec = yamldecode(file("${path.module}/routes.yaml"))

  routes = {
    for r in local.spec.routes : r.hostname => {
      service = r.service
      access  = try(r.access, false)
      # one() fails the plan if a hostname matches zero or multiple zones.
      zone = one([for z in local.spec.zones : z if r.hostname == z || endswith(r.hostname, ".${z}")])
    }
  }

  protected = { for h, r in local.routes : h => r if r.access }
}

data "cloudflare_zone" "this" {
  for_each = toset(local.spec.zones)
  filter   = { name = each.key }
}

# --- Tunnel ingress -----------------------------------------------------------
# Replaces the dashboard's "Public Hostnames" list wholesale: anything added by
# hand in the dashboard is removed on the next apply.

resource "cloudflare_zero_trust_tunnel_cloudflared_config" "this" {
  account_id = var.account_id
  tunnel_id  = var.tunnel_id

  config = {
    ingress = concat(
      [
        for r in local.spec.routes : {
          hostname       = r.hostname
          service        = r.service
          origin_request = try(r.no_tls_verify, false) ? { no_tls_verify = true } : null
        }
      ],
      [{ service = "http_status:404" }],
    )
  }
}

# --- DNS ----------------------------------------------------------------------

resource "cloudflare_dns_record" "tunnel" {
  for_each = local.routes

  zone_id = data.cloudflare_zone.this[each.value.zone].zone_id
  name    = each.key
  type    = "CNAME"
  content = "${var.tunnel_id}.cfargotunnel.com"
  proxied = true
  ttl     = 1
  comment = "Managed by setiadyslab/cloudflare (OpenTofu)"
}

import {
  for_each = var.dns_record_imports
  to       = cloudflare_dns_record.tunnel[each.key]
  id       = each.value
}

# --- Access -------------------------------------------------------------------

resource "cloudflare_zero_trust_access_policy" "owners" {
  account_id       = var.account_id
  name             = "setiadyslab owners"
  decision         = "allow"
  session_duration = var.access_session_duration
  include          = [for e in var.access_allowed_emails : { email = { email = e } }]
}

resource "cloudflare_zero_trust_access_application" "this" {
  for_each = local.protected

  account_id       = var.account_id
  name             = each.key
  domain           = each.key
  type             = "self_hosted"
  session_duration = var.access_session_duration

  policies = [{
    id         = cloudflare_zero_trust_access_policy.owners.id
    precedence = 1
  }]
}
