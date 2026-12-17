# Services

One directory per service. Each contains:

- `deploy.yaml` — the compose file (this repo is public: **no secrets in here, ever**)
- `sample.env` — committed template of the environment, required whenever the stack reads one
- non-compose config that belongs to the service (`traefik/traefik.yml`, `dokploy/traefik.yml`)

Real environment values live in Dokploy's environment settings (or, for the core services,
in a `.env` on the server). They are never committed.

## Who deploys what

| Stacks | Deployed by | Runs from |
|---|---|---|
| everything not listed below | [Dokploy](https://dokploy.com) (`dokploy.selfrun.net`, project `apps`), from this repo | `/etc/dokploy/compose/<generated>/code` |
| `traefik` (project `edge`) | by hand | `~/traefik` |
| `pihole`, `portainer`, `registry` | by hand | a checkout of this repo on the server |
| `selfrun` (cloudflared) | by hand | `~/deploys/selfrun` |

The hand-managed ones are the bootstrap layer (ingress, tunnel, DNS, management, image
distribution): a bad repo deploy shouldn't be able to take them down. Their `deploy.yaml`
here is the record of what runs; **changing it does nothing until it is applied on the
server by hand**.

For the rest, a push to `main` that touches `docker/<dir>/` runs the Deploy workflow
(`.github/scripts/dokploy-deploy.py`): it finds the Dokploy compose service whose name
equals the file's `name:`, makes its domains match the `dokploy.domains` label, uploads the
compose file and deploys. Only Dokploy services whose description starts with
`Managed by baely/infra` are touched. Deleting a directory does not remove the Dokploy
service; remove that in Dokploy.

## Directory names

A plain name, lowercase, words joined with `-`. The `github.com_<org>_<repo>` directories
are legacy names from the retired scout sync; they are kept as they are, and new services
don't use the pattern.

## House style

`.github/scripts/lint-compose.py` enforces this on every pull request. Template:

```yaml
# What the service is, where it is reachable, anything surprising about it.
name: example

services:
  example:
    image: registry.baileys.dev/example:latest
    container_name: example
    restart: unless-stopped
    env_file: .env
    environment:
      ADDR: ":8080"
      BASE_URL: https://example.baileys.dev
      API_KEY: ${API_KEY:?set in .env}
      TZ: Australia/Melbourne
    ports:
      - "192.168.0.82:9000:9000"
    volumes:
      - example-data:/data
    labels:
      - dokploy.domains=example.baileys.dev:8080
    networks:
      - web

volumes:
  example-data:
    name: example-data

networks:
  web:
    external: true
```

- **Layout.** Header comment, then `name`, `x-*`, `configs`, `services`, `volumes`, `networks`,
  with a blank line between blocks and between services. Two-space indent.
- **Service keys**, in this order: `image`, `build`, `container_name`, `entrypoint`, `command`, `init`,
  `user`, `restart`, `network_mode`, `depends_on`, `deploy`, `env_file`, `environment`, `ports`,
  `extra_hosts`, `devices`, `volumes`, `configs`, `labels`, `networks`, `healthcheck`, `cap_add`,
  `cap_drop`, `security_opt`, `privileged`, `read_only`, `sysctls`, `shm_size`, `mem_limit`,
  `memswap_limit`.
- **`name:`** is the key the Deploy workflow looks the stack up by in Dokploy. It is *not* the
  compose project name on the server: Dokploy runs every stack under a generated one
  (`compose-<words>-<id>`). So nothing may rely on a project prefix.
- **`container_name`** on every service, because otherwise the container is called
  `compose-<words>-<id>-<service>-1`. Single-service stacks use the service name; multi-service
  stacks use `<stack>-<service>`. The exception is a service that runs as replicas.
- **`restart: unless-stopped`** everywhere.
- **Volumes** always carry an explicit `name:` (plus `external: true` when the volume predates
  the stack), for the same reason. Names of existing volumes are never changed: that is where
  the data is.
- **Environment.** `env_file: .env`, bare. `environment` is a map, quoting only values YAML
  would mistype (`"8080"`, `"true"`, `":8080"`, `""`). Anything interpolated is written
  `${VAR:?set in .env}` so a missing value fails the deploy instead of becoming an empty
  string, or `${VAR:-default}` when it is optional. Every such variable is in `sample.env`.
- **Timezone**, where a service needs one: `Australia/Melbourne`.
- **Ports** are double-quoted, and bound to the LAN address (`192.168.0.82:`) unless they
  must be public.
- **Labels** are an unquoted list of `key=value`.
- **Images.** Third-party images are pinned to a version. Own images float on `:latest`. An own
  image can instead be built on every deploy from a public repo, with a git URL as `build.context` (see devhouse-mmo).
  (The `media` stack still floats on `:latest`; pinning it is open.)
- **Databases** get a `healthcheck`, and what needs them waits with
  `depends_on: condition: service_healthy`.
- **Files.** Dokploy receives only the compose text, so a config file cannot be bind-mounted
  from the repo: inline it with `configs: content:` (see `redirector/`). Host data stays where
  it is, mounted by absolute path.

## Routing

Routing is declared with one label on the service that serves it:

```yaml
labels:
  - dokploy.domains=app.baileys.dev:8080,app.selfrun.net:8080
```

The hostname decides the audience:

| Hostname | Audience |
|---|---|
| `<name>.selfrun.net` | Cloudflare Access, tunnel only |
| `<name>.baileys.dev`, `<name>.xbd.au`, `devhou.se`, `devh.se` | public |

The core Traefik (`traefik/`) forwards any hostname it has no older route for to Dokploy's
own Traefik (`dokploy/`), which reaches the service over `dokploy-network` (Dokploy attaches
it; it is not written in the compose file).

Four services keep raw Traefik labels because a Dokploy domain cannot express them: `ip`
(IP-address host), `hop` (TCP on `bly.au`), `redirector` and `staticer` (wildcards and the
catch-all). Those, and the hand-managed services behind the core Traefik, join the external
`web` network and pin `traefik.docker.network=web`.

## Networks

- `web` (external) is also how stacks reach each other by service name
  (`http://bank:8080`, `http://traccar:5055`).
- A service that names any network must list `default` too if it talks to siblings in its
  own stack (see `chatwoot`, `immich`, `media`).
- The shared Postgres (`pg_transactions`) publishes no host port; consumers (traccar, txn)
  reach it as `pg_transactions:5432` over the `pg` network it creates.
