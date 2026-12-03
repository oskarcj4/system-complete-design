"""Strict static checks on every compose file. Deterministic: no container starts.

Each test reads the config normalized by Docker and fails with the service and the rule broken.
"""
import os
import re

import pytest

from conftest import COMPOSE_FILES, services

STRICT_DIGEST = os.environ.get("STRICT_DIGEST") == "1"
FORBIDDEN_CAPS = {"ALL", "SYS_ADMIN", "NET_ADMIN", "SYS_PTRACE", "SYS_MODULE", "DAC_READ_SEARCH"}
SECRET_KEYS = re.compile(r"(PASSWORD|SECRET|TOKEN|API_KEY)$", re.IGNORECASE)


def test_there_are_compose_files():
    assert COMPOSE_FILES, "no compose file matched COMPOSE_GLOB"


def test_project_has_explicit_name(compose):
    path, cfg = compose
    assert cfg.get("name"), f"{path}: set a top-level `name:` so projects never collide"


def test_images_are_pinned(compose):
    path, cfg = compose
    for name, svc in services(cfg):
        image = svc.get("image")
        if image is None:
            assert svc.get("build"), f"{path}:{name}: needs image or build"
            continue
        if STRICT_DIGEST:
            assert "@sha256:" in image, f"{path}:{name}: pin by digest ({image})"
        tag = image.split("@")[0].rsplit("/", 1)[-1]
        assert ":" in tag, f"{path}:{name}: image without tag ({image})"
        assert not tag.endswith(":latest"), f"{path}:{name}: `latest` is not reproducible"


def test_ports_bind_to_localhost(compose):
    path, cfg = compose
    for name, svc in services(cfg):
        for port in svc.get("ports") or []:
            ip = port.get("host_ip")
            assert ip == "127.0.0.1", f"{path}:{name}: port {port.get('published')} open on {ip or '0.0.0.0'}"


def test_no_privileged_or_host_namespaces(compose):
    path, cfg = compose
    for name, svc in services(cfg):
        assert not svc.get("privileged"), f"{path}:{name}: privileged"
        assert svc.get("network_mode") != "host", f"{path}:{name}: network_mode host"
        assert svc.get("pid") != "host", f"{path}:{name}: pid host"
        assert svc.get("ipc") != "host", f"{path}:{name}: ipc host"
        caps = {c.upper() for c in svc.get("cap_add") or []}
        assert not caps & FORBIDDEN_CAPS, f"{path}:{name}: forbidden capabilities {caps & FORBIDDEN_CAPS}"


def test_no_docker_socket_and_bind_mounts_safe(compose):
    path, cfg = compose
    for name, svc in services(cfg):
        for vol in svc.get("volumes") or []:
            source = str(vol.get("source", "")).replace("\\", "/")
            assert "docker.sock" not in source, f"{path}:{name}: mounts the Docker socket"
            if vol.get("type") != "bind":
                continue
            assert source not in ("/", "C:/", "c:/"), f"{path}:{name}: mounts the host root"
            if source.lower().endswith("progreso.db") or source.lower().endswith((".sql", ".conf")):
                assert vol.get("read_only"), f"{path}:{name}: {source} must be mounted :ro"


def test_every_service_has_healthcheck(compose):
    path, cfg = compose
    for name, svc in services(cfg):
        hc = svc.get("healthcheck") or {}
        assert hc and not hc.get("disable"), f"{path}:{name}: missing healthcheck"
        assert hc.get("test"), f"{path}:{name}: healthcheck without test"


def test_secrets_are_not_real(compose):
    """Lab credentials are allowed only when short, local and obviously fake; flag long literals."""
    path, cfg = compose
    for name, svc in services(cfg):
        for key, value in (svc.get("environment") or {}).items():
            if SECRET_KEYS.search(key) and value and not str(value).startswith("${"):
                assert len(str(value)) <= 16, (
                    f"{path}:{name}: {key} looks like a real secret; use ${{VAR}} from .env")


@pytest.mark.parametrize("compose_file", COMPOSE_FILES, ids=[f.parent.name for f in COMPOSE_FILES])
def test_config_is_deterministic(compose_file):
    from conftest import compose_config
    assert compose_config(compose_file) == compose_config(compose_file)
