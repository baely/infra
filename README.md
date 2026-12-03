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
4. Record it here: `apps/<name>.yaml` for a single image, `stacks/<name>/` for a compose stack.

## Layout

- `apps/`: single-image apps (image, domains, mounts, env names).
- `stacks/`: compose stacks. `compose.yaml` is what Dokploy runs, `env.example` lists variable names, `domains.yaml` lists Dokploy domains.
- `edge/`: the pieces that run outside Dokploy because Dokploy depends on them: traefik, pihole, registry, cloudflared, portainer.

Four stacks (`ip`, `hop`, `redirector`, `staticer`) carry Traefik labels and join the `web` network, so the edge Traefik routes them directly. Their rules (raw IP, TCP, regex, catch-all) can't be written as Dokploy domains.

## What runs

| Name | Kind | Hostnames |
|---|---|---|
| [chatwoot](stacks/chatwoot/) | stack | `chatwoot.xbd.au` |
| [devhouse-mmo](stacks/devhouse-mmo/) | stack | `mmo.devh.se` |
| [hop](stacks/hop/) | stack | routed by labels in the compose file |
| [imgai](stacks/imgai/) | stack | `igen.selfrun.net`, `imgai.lc.xbd.au` |
| [immich](stacks/immich/) | stack | `immich.xbd.au` |
| [ip](stacks/ip/) | stack | routed by labels in the compose file |
| [media](stacks/media/) | stack | `qbit.selfrun.net`, `qbit.int.xbd.au`, `jellyfin.int.xbd.au`, `flaresolverr.int.xbd.au`, `prowlarr.int.xbd.au`, `radarr.selfrun.net`, `radarr.int.xbd.au`, `sonarr.int.xbd.au`, `bazarr.int.xbd.au`, `autobrr.int.xbd.au`, `seerr.xbd.au`, `tautulli.int.xbd.au`, `wizarr.int.xbd.au`, `offline.int.xbd.au` |
| [redirector](stacks/redirector/) | stack | routed by labels in the compose file |
| [staticer](stacks/staticer/) | stack | routed by labels in the compose file |
| [tdarr](stacks/tdarr/) | stack | `tdarr.int.xbd.au` |
| [traccar](stacks/traccar/) | stack | `traccar.int.xbd.au`, `traccar.xbd.au`, `tp.xbd.au` |
| [bank](apps/bank.yaml) | app | `bank.baileys.dev` |
| [casino](apps/casino.yaml) | app | `casino.baileys.dev` |
| [eink](apps/eink.yaml) | app | `timetable.baileys.dev` |
| [hermes](apps/hermes.yaml) | app | `hermes.baileys.app`, `hermes.baileys.dev` |
| [home-assistant](apps/home-assistant.yaml) | app | `ha.xbd.au` |
| [invoice](apps/invoice.yaml) | app | `invoice.selfrun.net` |
| [jumpbox](apps/jumpbox.yaml) | app (stopped) | `box.selfrun.net` |
| [karma](apps/karma.yaml) | app | `karma.devhou.se` |
| [location](apps/location.yaml) | app (stopped) | `track.baileys.dev` |
| [menu](apps/menu.yaml) | app | `menu.baileys.dev` |
| [notes](apps/notes.yaml) | app | `notes.baileys.dev` |
| [officetracker](apps/officetracker.yaml) | app | `office.baileys.dev`, `officetracker.baileys.app` |
| [plan](apps/plan.yaml) | app | `plan.devhou.se` |
| [study](apps/study.yaml) | app | `study.baileys.dev` |
| [txn](apps/txn.yaml) | app | `baileyneeds.coffee`, `events.baileys.dev`, `isbaileybutlerintheoffice.today` |
| [uncovr](apps/uncovr.yaml) | app | `uncovr.baileys.dev` |
| [workshop](apps/workshop.yaml) | app | `workshop.selfrun.net` |

## Secrets

Values live in Dokploy's environment settings, or in `.env` files beside the edge compose files on the server. Only variable names are committed.
