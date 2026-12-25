terraform {
  required_version = ">= 1.7.0" # for_each on import blocks

  required_providers {
    cloudflare = {
      source  = "cloudflare/cloudflare"
      version = "~> 5.0"
    }
  }
}

# Token comes from CLOUDFLARE_API_TOKEN; never put it in a file in this repo.
provider "cloudflare" {}
