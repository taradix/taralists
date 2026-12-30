"""Integration tests for the borgmatic service."""

from subprocess import PIPE, STDOUT

import pytest
from pytest_xdocker.docker import docker

from taralists.testing.psql import psql


def borgmatic(service, *args):
    """Run borgmatic in the service."""
    return docker.exec_(service.name).with_command("borgmatic", *args).execute()


def query(service, compose_env, sql):
    """Run SQL on the mailman database from the service, as DBUSER."""
    command = (
        psql
        .with_host("taralists-database")
        .with_username(compose_env["DBUSER"])
        .with_dbname(compose_env["DBNAME"])
        .with_command(sql)
        .with_optionals("--tuples-only", "--no-align", "--set=ON_ERROR_STOP=1")
    )
    return docker.exec_(service.name).with_env("PGPASSWORD", compose_env["DBPASS"]).with_command(*command).execute()


def shell(service, command):
    """Run a shell command in the service."""
    return docker.exec_(service.name).with_command("sh", "-c", command).execute()


def test_borgmatic_restore_database(borgmatic_service, compose_env):
    """Restoring the latest archive should bring back a deleted row."""
    query(
        borgmatic_service,
        compose_env,
        "DROP TABLE IF EXISTS borgmatic_test; CREATE TABLE borgmatic_test AS SELECT md5(random()::text) AS value",
    )
    value = query(borgmatic_service, compose_env, "SELECT value FROM borgmatic_test").strip()
    borgmatic(borgmatic_service, "create")
    query(borgmatic_service, compose_env, "DELETE FROM borgmatic_test")

    borgmatic(borgmatic_service, "restore", "--repository", "volume", "--archive", "latest")

    assert query(borgmatic_service, compose_env, "SELECT value FROM borgmatic_test").strip() == value


def test_borgmatic_restore_mailman_core(borgmatic_service):
    """Extracting the latest archive, like the README's restore, should bring back a deleted mailman-core file."""
    shell(borgmatic_service, "echo content > /backup/mailman-core/restore-test")
    borgmatic(borgmatic_service, "create")
    shell(borgmatic_service, "rm /backup/mailman-core/restore-test")

    borgmatic(borgmatic_service, "extract", "--repository", "volume", "--archive", "latest", "--path", "backup/mailman-core", "--destination", "/")

    assert shell(borgmatic_service, "cat /backup/mailman-core/restore-test") == "content\n"


@pytest.fixture(scope="module")
def archived_paths(borgmatic_service):
    """Paths in a new archive."""
    borgmatic(borgmatic_service, "create")
    return borgmatic(borgmatic_service, "list", "--archive", "latest", "--format", "{path}{NL}").splitlines()


def test_borgmatic_archives_database(archived_paths, compose_env):
    """The latest archive should contain the dump of the mailman database."""
    assert any(p.endswith(f"/postgresql_databases/taralists-database/{compose_env['DBNAME']}") for p in archived_paths)


def test_borgmatic_archives_mailman_core(archived_paths):
    """The latest archive should contain mailman-core's data, without its logs."""
    assert "backup/mailman-core/var" in archived_paths
    assert not any(p.startswith("backup/mailman-core/var/logs") for p in archived_paths)


def test_borgmatic_finds_latest_archive_from_a_new_container(archived_paths, compose_server):
    """A new container, like after a deploy, should find the archives of the previous one."""
    result = (
        compose_server("crond: crond")
        .compose(docker)
        .run("borgmatic")
        .with_remove()
        .with_command("borgmatic", "list", "--archive", "latest", "--format", "{path}{NL}")
        .execute(stdout=PIPE, stderr=STDOUT, text=True)
    )

    assert "backup/mailman-core/var" in result.stdout.splitlines()
