"""Shared fixtures for the strict container tests.

Each compose file is normalized with `docker compose config --format json`,
so the static tests read exactly what Docker would run, without starting anything.
"""
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
COMPOSE_GLOB = os.environ.get("COMPOSE_GLOB", "borradores/*/compose.yaml")
COMPOSE_FILES = sorted(ROOT.glob(COMPOSE_GLOB))


def pytest_configure(config):
    config.addinivalue_line("markers", "runtime: starts containers (needs RUN_CONTAINER_TESTS=1)")


def pytest_collection_modifyitems(config, items):
    if os.environ.get("RUN_CONTAINER_TESTS") == "1":
        return
    skip = pytest.mark.skip(reason="set RUN_CONTAINER_TESTS=1 to start containers")
    for item in items:
        if "runtime" in item.keywords:
            item.add_marker(skip)


@pytest.fixture(scope="session", autouse=True)
def docker_available():
    if shutil.which("docker") is None:
        pytest.fail("docker is not on PATH")


def compose_config(compose_file):
    out = subprocess.run(
        ["docker", "compose", "-f", str(compose_file), "config", "--format", "json"],
        capture_output=True, text=True, timeout=60, check=False,
    )
    assert out.returncode == 0, f"{compose_file}: invalid compose file\n{out.stderr}"
    return json.loads(out.stdout)


def compose_ids():
    return [f.parent.name for f in COMPOSE_FILES]


@pytest.fixture(params=COMPOSE_FILES, ids=compose_ids())
def compose(request):
    return request.param, compose_config(request.param)


def services(cfg):
    return sorted((cfg.get("services") or {}).items())
