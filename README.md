# Infrastructure

This repository contains the infrastructure for my self-hosted services.

Services are deployed by Dokploy from the compose files in `docker/`; the workflows in
`.github/` do the deploying and lint the compose files.

## Domains

The following domains point to this infrastructure:
- baileys.dev and *.baileys.dev
- baileys.app and *.baileys.app (mostly redirects to their new homes)
- baileys.page and *.baileys.page
- xbd.au and *.xbd.au
- *.selfrun.net (Cloudflare Tunnel, behind Cloudflare Access)
- devhou.se, devh.se and their subdomains, including *.judd.devhou.se
- bly.au
- isbaileybutlerintheoffice.today
- baileyneeds.coffee

See [docker/README.md](docker/README.md) for how services are laid out, styled and deployed.
