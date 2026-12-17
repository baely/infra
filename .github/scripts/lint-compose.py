#!/usr/bin/env python3
"""Check every docker/<service>/deploy.yaml against the house style in docker/README.md.

    python3 .github/scripts/lint-compose.py [docker/<service>/deploy.yaml ...]

With no arguments it checks every docker/*/deploy.yaml. Exits 1 if anything is off.
It reads the YAML node tree (not the loaded values) so it can see key order and quoting.
"""
import glob, importlib.util, os, re, sys

import yaml

TOP_ORDER = ["name", "x-", "configs", "services", "volumes", "networks"]
SERVICE_ORDER = [
    "image", "build", "container_name", "entrypoint", "command", "init", "user", "restart", "network_mode",
    "depends_on", "deploy", "env_file", "environment", "ports", "extra_hosts", "devices", "volumes",
    "configs", "labels", "networks", "healthcheck", "cap_add", "cap_drop", "security_opt",
    "privileged", "read_only", "sysctls", "shm_size", "mem_limit", "memswap_limit",
]
INTERPOLATION = re.compile(r"(?<!\$)\$\{([A-Za-z_][A-Za-z0-9_]*)([^}]*)\}")
HERE = os.path.dirname(os.path.abspath(__file__))


def deploy_script():
    """The deploy script's own label parser, so the lint fails when it would misread a file."""
    for k in ("DOKPLOY_API_KEY", "CF_ACCESS_CLIENT_ID", "CF_ACCESS_CLIENT_SECRET"):
        os.environ.setdefault(k, "lint")
    spec = importlib.util.spec_from_file_location("dokploy_deploy", os.path.join(HERE, "dokploy-deploy.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def pairs(node):
    """(key, key node, value node) of a mapping, merge keys (<<) left out."""
    return [(k.value, k, v) for k, v in node.value if k.value != "<<"]


def merged(node):
    """{key: value node} of a mapping with its `<<: *anchor` parents folded in."""
    out = {}
    for k, v in node.value:
        if k.value == "<<":
            for parent in v.value if isinstance(v, yaml.SequenceNode) else [v]:
                out.update(merged(parent))
    out.update({k: v for k, _, v in pairs(node)})
    return out


def check_order(keys, order, where, err):
    def rank(key):
        for i, o in enumerate(order):
            if key == o or (o.endswith("-") and key.startswith(o)):
                return i
        return None

    last = -1
    for key, node in keys:
        r = rank(key)
        if r is None:
            err(node, f"{where}: unknown key '{key}' (add it to the order in lint-compose.py and docker/README.md)")
        elif r < last:
            err(node, f"{where}: '{key}' is out of order, expected {' > '.join(order)}")
        else:
            last = r


def lint(path, parser):
    errors = []
    text = open(path).read()

    def err(node, msg):
        line = node if isinstance(node, int) else node.start_mark.line + 1
        errors.append(f"{path}:{line}: {msg}")

    for n, line in enumerate(text.split("\n"), 1):
        if "\t" in line:
            err(n, "tab character")
        if line != line.rstrip():
            err(n, "trailing whitespace")
    if not text.endswith("\n") or text.endswith("\n\n"):
        err(text.count("\n") + 1, "file must end with exactly one newline")

    root = yaml.compose(text)
    top = pairs(root)
    if not top or top[0][0] != "name":
        err(1, "`name:` must be the first key (after the header comment)")
    check_order([(k, kn) for k, kn, _ in top], TOP_ORDER, "top level", err)
    tops = {k: v for k, _, v in top}

    domains = {}
    for svc, key_node, node in pairs(tops["services"]) if "services" in tops else []:
        if key_node.start_mark.column != 2:
            err(key_node, f"service '{svc}' must be indented by exactly two spaces")
        check_order([(k, kn) for k, kn, _ in pairs(node)], SERVICE_ORDER, f"service '{svc}'", err)
        s = merged(node)
        if "image" not in s:
            err(key_node, f"service '{svc}' has no image")
        if "restart" not in s or s["restart"].value != "unless-stopped":
            err(s.get("restart", key_node), f"service '{svc}': restart must be unless-stopped")
        replicated = "deploy" in s and "replicas" in merged(s["deploy"])
        if "container_name" not in s and not replicated:
            err(key_node, f"service '{svc}' needs a container_name (Dokploy's generated names are unreadable)")
        if "env_file" in s:
            e = s["env_file"]
            if not isinstance(e, yaml.ScalarNode) or e.style or not (e.value == ".env" or e.value.startswith("/")):
                err(e, f"service '{svc}': write `env_file: .env` (bare, unquoted)")
        if "environment" in s and not isinstance(s["environment"], yaml.MappingNode):
            err(s["environment"], f"service '{svc}': environment must be a map (KEY: value), not a list")
        if "ports" in s:
            for p in s["ports"].value:
                if not isinstance(p, yaml.ScalarNode) or p.style != '"':
                    err(p, f"service '{svc}': ports must be double-quoted strings")
        if "labels" in s:
            if not isinstance(s["labels"], yaml.SequenceNode):
                err(s["labels"], f"service '{svc}': labels must be a list of key=value")
            else:
                for label in s["labels"].value:
                    if label.style:
                        err(label, f"service '{svc}': labels are written unquoted")
                    if label.value.startswith("dokploy.domains="):
                        for item in label.value.split("=", 1)[1].split(","):
                            host, _, port = item.strip().rpartition(":")
                            domains[host] = (svc, int(port) if port.isdigit() else port)

    for vol, key_node, node in pairs(tops["volumes"]) if "volumes" in tops else []:
        if not isinstance(node, yaml.MappingNode) or "name" not in merged(node):
            err(key_node, f"volume '{vol}' needs an explicit `name:` (the project prefix is Dokploy's, not ours)")

    if parser.wanted_domains(text) != domains:
        err(1, f"dokploy-deploy.py reads the dokploy.domains labels as {parser.wanted_domains(text)}, the YAML says {domains}")

    # Interpolated variables fail closed and are documented in sample.env.
    required = set()
    for n, line in enumerate(text.split("\n"), 1):
        if line.lstrip().startswith("#"):
            continue
        for var, rest in INTERPOLATION.findall(line):
            if rest.startswith((":?", "?")):
                required.add(var)
            elif not rest.startswith((":-", "-")):
                err(n, f"${{{var}}} needs a guard (${{{var}:?set in .env}}) or a default (${{{var}:-value}})")
    uses_env_file = any("env_file" in merged(node) for _, _, node in pairs(tops["services"])) if "services" in tops else False
    sample = os.path.join(os.path.dirname(path), "sample.env")
    if required or uses_env_file:
        if not os.path.exists(sample):
            err(1, "the stack reads an environment file but has no sample.env next to it")
        else:
            documented = set(re.findall(r"(?m)^#?\s*([A-Za-z_][A-Za-z0-9_]*)=", open(sample).read()))
            for var in sorted(required - documented):
                err(1, f"${{{var}}} is not in sample.env")
    return errors


def main(paths):
    paths = paths or sorted(glob.glob("docker/*/deploy.yaml"))
    parser = deploy_script()
    errors = [e for p in paths for e in lint(p, parser)]
    for e in errors:
        print(f"::error::{e}" if os.environ.get("GITHUB_ACTIONS") else e)
    print(f"{len(paths)} compose files checked, {len(errors)} problems")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
