"""Unit tests for the psql command."""

from taralists.testing.psql import psql


def test_psql_chained():
    command = (
        psql
        .with_host("10.0.0.1")
        .with_username("bob")
        .with_dbname("prod")
        .with_command("SELECT VERSION();")
    )
    assert command == ["psql", "--host", "10.0.0.1", "--username", "bob", "--dbname", "prod", "--command", "SELECT VERSION();"]
