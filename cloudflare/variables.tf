variable "account_id" {
  description = "Cloudflare account ID (the `a` field of the tunnel token)."
  type        = string
}

variable "tunnel_id" {
  description = "ID of the existing remotely-managed tunnel run by the host's cloudflared systemd service (the `t` field of the tunnel token)."
  type        = string
}

variable "access_allowed_emails" {
  description = "Emails allowed through Cloudflare Access on routes with `access: true`."
  type        = list(string)

  validation {
    condition     = length(var.access_allowed_emails) > 0
    error_message = "At least one email is required, or every Access-protected route is unreachable."
  }
}

variable "access_session_duration" {
  description = "How long an Access login lasts before re-authenticating."
  type        = string
  default     = "24h"
}

variable "dns_record_imports" {
  description = "hostname => \"<zone_id>/<record_id>\" for CNAMEs that already exist in Cloudflare. Filled by scripts/generate-imports.sh; only needed for the first apply."
  type        = map(string)
  default     = {}
}
