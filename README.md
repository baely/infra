# Infrastructure

What runs on the home server, and how it is wired. This repo is the source of truth for the layout; secret values are not in it.

## How it works

- **Dokploy** deploys every app. Console: `dokploy.int.xbd.au` (LAN) or `dokploy.selfrun.net` (Cloudflare Access). Agents deploy with a Dokploy API key, not SSH.
- **Edge Traefik** (`edge/traefik`) owns ports 80/443, TLS certificates, the LAN allowlist and the Cloudflare tunnel entrypoint. Any hostname it doesn't have an older route for is forwarded to Dokploy's own Traefik (`edge/dokploy-traefik`).
- **The hostname decides who can reach an app:**

| Hostname | Audience | Enforced by |
|---|---|---|
| `<name>.int.xbd.au` | LAN only | IP allowlist on the edge |
| `<name>.selfrun.net` | you, from anywhere | Cloudflare Access; tunnel entrypoint only |
| `<name>.baileys.dev`, `<name>.xbd.au`, `devhou.se`, `devh.se` | public | the app's own auth, or none |

## Deploying an app

1. Create the app or compose stack in Dokploy (project `apps`).
2. Add a domain with HTTPS **off**, no custom entrypoint, and the container's real port.
3. Pick the hostname for the audience you want (table above).
4. Record it here in `docker/<name>/`: `app.yaml` for a single image, `compose.yaml` for a compose stack.

## Layout

- `docker/<name>/`: one folder per app. A single-image app has `app.yaml` (image, domains, mounts, env names). A compose stack has `compose.yaml` (what Dokploy runs), `env.example` (variable names) and `domains.yaml` (Dokploy domains).
- `edge/`: the pieces that run outside Dokploy because Dokploy depends on them: traefik, pihole, registry, cloudflared, portainer.

Four stacks (`ip`, `hop`, `redirector`, `staticer`) carry Traefik labels and join the `web` network, so the edge Traefik routes them directly. Their rules (raw IP, TCP, regex, catch-all) can't be written as Dokploy domains.

## What runs

| Name | Kind | Hostnames |
|---|---|---|
| [chatwoot](docker/chatwoot/) | stack | `chatwoot.xbd.au` |
| [devhouse-mmo](docker/devhouse-mmo/) | stack | `mmo.devh.se` |
| [hop](docker/hop/) | stack | routed by labels in the compose file |
| [immich](docker/immich/) | stack | `immich.xbd.au` |
| [ip](docker/ip/) | stack | routed by labels in the compose file |
| [media](docker/media/) | stack | `qbit.selfrun.net`, `qbit.int.xbd.au`, `jellyfin.int.xbd.au`, `flaresolverr.int.xbd.au`, `prowlarr.int.xbd.au`, `radarr.selfrun.net`, `radarr.int.xbd.au`, `sonarr.int.xbd.au`, `bazarr.int.xbd.au`, `autobrr.int.xbd.au`, `seerr.xbd.au`, `tautulli.int.xbd.au`, `wizarr.int.xbd.au`, `offline.int.xbd.au` |
| [redirector](docker/redirector/) | stack | routed by labels in the compose file |
| [staticer](docker/staticer/) | stack | routed by labels in the compose file |
| [tdarr](docker/tdarr/) | stack | `tdarr.int.xbd.au` |
| [traccar](docker/traccar/) | stack | `traccar.int.xbd.au`, `traccar.xbd.au`, `tp.xbd.au` |
| [bank](docker/bank/app.yaml) | app | `bank.baileys.dev` |
| [casino](docker/casino/app.yaml) | app | `casino.baileys.dev` |
| [eink](docker/eink/app.yaml) | app | `timetable.baileys.dev` |
| [hermes](docker/hermes/app.yaml) | app | `hermes.baileys.app`, `hermes.baileys.dev` |
| [home-assistant](docker/home-assistant/app.yaml) | app | `ha.xbd.au` |
| [invoice](docker/invoice/app.yaml) | app | `invoice.selfrun.net` |
| [jumpbox](docker/jumpbox/app.yaml) | app (stopped) | `box.selfrun.net` |
| [karma](docker/karma/app.yaml) | app | `karma.devhou.se` |
| [location](docker/location/app.yaml) | app (stopped) | `track.baileys.dev` |
| [menu](docker/menu/app.yaml) | app | `menu.baileys.dev` |
| [notes](docker/notes/app.yaml) | app | `notes.baileys.dev` |
| [officetracker](docker/officetracker/app.yaml) | app | `office.baileys.dev`, `officetracker.baileys.app` |
| [plan](docker/plan/app.yaml) | app | `plan.devhou.se` |
| [study](docker/study/app.yaml) | app | `study.baileys.dev` |
| [txn](docker/txn/app.yaml) | app | `baileyneeds.coffee`, `events.baileys.dev`, `isbaileybutlerintheoffice.today` |
| [uncovr](docker/uncovr/app.yaml) | app | `uncovr.baileys.dev` |
| [workshop](docker/workshop/app.yaml) | app | `workshop.selfrun.net` |

## Secrets

Values live in Dokploy's environment settings, or in `.env` files beside the edge compose files on the server. Only variable names are committed.
