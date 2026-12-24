"""Service fixtures."""

import os
import re
import ssl
from functools import partial
from http.client import HTTPSConnection

import pytest
from pytest_xdocker.compose import ComposeServer, PullPolicy
from pytest_xdocker.docker import docker


@pytest.fixture(scope="session")
def env_vars(compose_project_name):
    """Environment variables for the services.

    Static because they are persisted in volumes, e.g. database-vol-1.
    """
    server_hostname = "test.local"
    return {
        "COMPOSE_PROJECT_NAME": compose_project_name,
        "BORG_PASSPHRASE": "test",
        "DBNAME": "test",
        "DBUSER": "test",
        "DBPASS": "test",
        "HYPERKITTY_API_KEY": "test",
        "SECRET_KEY": "test",
        "SERVER_HOSTNAME": server_hostname,
        "MAILMAN_ADMIN_USER": "admin",
        "MAILMAN_ADMIN_EMAIL": f"admin@{server_hostname}",
        "MAILMAN_ADMIN_PASSWORD": "test",
        "MAILMAN_REST_PASSWORD": "test",
        "TZ": "UTC",
        "CERT_SELF_SIGNED": "1",
        "CERT_RELOAD_INTERVAL": "1",
    }


@pytest.fixture(scope="session")
def env_file(env_vars, request):
    """Environment file containing `env_vars`.

    Cached for troubleshooting purposes.
    """
    env_file = request.config.cache.makedir("taralists") / "env"
    with env_file.open("w") as f:
        for k, v in env_vars.items():
            f.write(f"{k}={v}\n")

    return env_file


@pytest.fixture(scope="session")
def compose_server(env_file, process, request):
    """Compose server built from source, or for the prebuilt images tagged IMAGE_TAG."""
    image_tag = os.environ.get("IMAGE_TAG")
    return partial(
        ComposeServer,
        env_file=env_file,
        compose_files=[request.config.rootpath.parent / "compose.yml"],
        build=not image_tag,
        pull=PullPolicy.MISSING if image_tag else None,
        process=process,
    )


@pytest.fixture(scope="session")
def borgmatic_service(compose_server, database_service, mailman_core_service):
    """Borgmatic service fixture, backing up to the borgmatic-repository volume."""
    server = compose_server("crond: crond")
    with server.run("borgmatic") as service:
        # Like its cron command, since nothing here starts borgmatic-init.
        docker.exec_(service.name).with_command("borgmatic", "repo-create", "--encryption", "repokey-blake2").execute()
        yield service


@pytest.fixture(scope="session")
def database_service(compose_server):
    """Database service fixture."""
    server = compose_server("database system is ready to accept connections")
    with server.run("database") as service:
        yield service


@pytest.fixture(scope="session")
def database_exporter_service(compose_server):
    """Database-exporter service fixture."""
    server = compose_server("Listening on")
    with server.run("database-exporter") as service:
        yield service


@pytest.fixture(scope="session")
def mailman_core_service(compose_server):
    """Mailman-core service fixture."""
    server = compose_server("Directory /opt/mailman/var")
    with server.run("mailman-core") as service:
        yield service


@pytest.fixture(scope="session")
def mailman_web_service(compose_server, mailman_core_service, env_vars):
    """Mailman-web service fixture."""
    server = compose_server(f"Domain {re.escape(env_vars['SERVER_HOSTNAME'])}")
    with server.run("mailman-web") as service:
        yield service


@pytest.fixture(scope="session")
def postfix_service(compose_server):
    """Postfix service fixture."""
    server = compose_server("starting the Postfix mail system")
    with server.run("postfix") as service:
        yield service


@pytest.fixture(scope="session")
def certbot_service(compose_server):
    """Certbot service fixture, with a self-signed dev cert."""
    server = compose_server("Ready")
    with server.run("certbot") as service:
        yield service


@pytest.fixture(scope="session")
def nginx_service(compose_server):
    """Nginx service fixture."""
    server = compose_server("start worker process")
    with server.run("nginx") as service:
        yield service


@pytest.fixture
def nginx_client(nginx_service):
    """Client to the nginx service fixture, over the self-signed dev cert."""
    client = HTTPSConnection(nginx_service.ip, timeout=5, context=ssl._create_unverified_context())  # noqa: S323
    yield client
    client.close()
