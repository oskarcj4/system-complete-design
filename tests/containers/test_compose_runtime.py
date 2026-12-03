"""Runtime checks: start each stack under a throwaway project and inspect it.

Opt-in: RUN_CONTAINER_TESTS=1 python -m pytest tests/containers -m runtime
Every stack runs as project `test_<folder>` and is removed with `down -v` scoped to that project,
so real lab volumes are never touched.
"""
import json
import subprocess

import pytest

from conftest import COMPOSE_FILES

pytestmark = pytest.mark.runtime
WAIT_SECONDS = 180


def run(*args, timeout=WAIT_SECONDS + 60):
    return subprocess.run(list(args), capture_output=True, text=True, timeout=timeout, check=False)


@pytest.fixture(params=COMPOSE_FILES, ids=[f.parent.name for f in COMPOSE_FILES])
def stack(request):
    path = request.param
    project = f"test_{path.parent.name.replace('-', '_')}"
    base = ["docker", "compose", "-p", project, "-f", str(path)]
    up = run(*base, "up", "-d", "--wait", "--wait-timeout", str(WAIT_SECONDS))
    try:
        assert up.returncode == 0, f"{path}: did not become healthy\n{up.stderr[-2000:]}"
        yield base
    finally:
        run(*base, "down", "-v", "--remove-orphans", timeout=120)


def containers(base):
    out = run(*base, "ps", "--all", "--format", "json")
    assert out.returncode == 0, out.stderr
    text = out.stdout.strip()
    if text.startswith("["):
        return json.loads(text)
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def test_all_services_healthy(stack):
    for c in containers(stack):
        assert c.get("State") == "running", f"{c.get('Service')}: state {c.get('State')}"
        assert c.get("Health") in ("healthy", ""), f"{c.get('Service')}: health {c.get('Health')}"


def test_published_ports_only_on_localhost(stack):
    for c in containers(stack):
        for p in c.get("Publishers") or []:
            if p.get("PublishedPort"):
                assert p.get("URL") in ("127.0.0.1", "::1"), f"{c.get('Service')}: published on {p.get('URL')}"


def test_containers_not_privileged_and_no_restarts(stack):
    for c in containers(stack):
        out = run("docker", "inspect", c["ID"], timeout=30)
        info = json.loads(out.stdout)[0]
        host = info["HostConfig"]
        assert not host.get("Privileged"), f"{c.get('Service')}: privileged at runtime"
        assert info.get("RestartCount", 0) == 0, f"{c.get('Service')}: restarted during startup"


def test_restart_is_idempotent(stack):
    """Restarting must bring every service back to healthy (deterministic boot)."""
    out = run(*stack, "restart")
    assert out.returncode == 0, out.stderr
    up = run(*stack, "up", "-d", "--wait", "--wait-timeout", str(WAIT_SECONDS))
    assert up.returncode == 0, up.stderr[-2000:]
