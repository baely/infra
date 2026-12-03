#!/usr/bin/env python3
"""Deploy docker/<service>/deploy.yaml through Dokploy.

The Dokploy compose service is found by the `name:` at the top of deploy.yaml.
Only services whose Dokploy description starts with "Managed by baely/infra" are
touched; anything else is skipped, so a service is opted in on purpose.
Env values stay in Dokploy; only the compose file comes from the repo.
"""
import json, os, re, sys, time, urllib.error, urllib.request

API = os.environ.get("DOKPLOY_URL", "https://dokploy.selfrun.net") + "/api"
HEADERS = {
    "x-api-key": os.environ["DOKPLOY_API_KEY"],
    "CF-Access-Client-Id": os.environ["CF_ACCESS_CLIENT_ID"],
    "CF-Access-Client-Secret": os.environ["CF_ACCESS_CLIENT_SECRET"],
    "Content-Type": "application/json",
    "User-Agent": "infra-deploy",
}
MARK = "Managed by baely/infra"


def api(path, body=None):
    req = urllib.request.Request(f"{API}/{path}", headers=HEADERS,
                                 data=json.dumps(body).encode() if body is not None else None)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            text = r.read().decode()
    except urllib.error.HTTPError as e:
        sys.exit(f"::error::Dokploy API {path} returned {e.code}: {e.read().decode()[:200]}")
    if text.lstrip().startswith("<"):
        sys.exit("::error::Got HTML instead of JSON: Cloudflare Access did not accept the service token")
    return json.loads(text) if text.strip() else None


def main(service, ref, sha):
    path = f"docker/{service}/deploy.yaml"
    if not os.path.exists(path):
        print(f"::notice::{service}: no deploy.yaml, nothing to deploy")
        return
    compose = open(path).read()
    m = re.search(r"(?m)^name:\s*['\"]?([A-Za-z0-9_.-]+)", compose)
    name = m.group(1) if m else service
    found = [c for p in api("project.all") for e in p["environments"] for c in e.get("compose", []) if c["name"] == name]
    if not found:
        print(f"::warning::{service}: no Dokploy compose service named '{name}', skipped")
        return
    cid = found[0]["composeId"]
    current = api(f"compose.one?composeId={cid}")
    if not (current.get("description") or "").startswith(MARK):
        print(f"::warning::{service}: Dokploy service '{name}' is not marked '{MARK}', skipped")
        return
    api("compose.update", {"composeId": cid, "sourceType": "raw", "composeFile": compose,
                           "description": f"{MARK} docker/{service} @ {sha[:7]} ({ref})"})
    api("compose.deploy", {"composeId": cid})
    status = "?"
    for _ in range(120):
        time.sleep(5)
        status = api(f"compose.one?composeId={cid}")["composeStatus"]
        if status in ("done", "error"):
            break
    if status != "done":
        sys.exit(f"::error::{service}: Dokploy deploy ended with status '{status}'")
    print(f"::notice::{service}: deployed '{name}' from {ref} @ {sha[:7]}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
