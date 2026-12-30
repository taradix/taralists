"""Integration tests for the Postfix service."""

import ipaddress
import socket

from pytest_xdocker.docker import docker


def get_postfix_banner(server, port=25):
    """Get the banner from Postfix."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(5)
        s.connect((server, port))
        banner = s.recv(1024).decode("utf-8")
        return banner.strip()


def test_postfix_service(postfix_service):
    """The Postfix service should return a banner."""
    banner = get_postfix_banner(postfix_service.ip)
    assert "ESMTP Postfix" in banner


def test_postfix_trusts_only_its_own_networks(postfix_service):
    """Postfix should trust loopback and its own Docker networks, not every private range."""
    networks = postfix_service.inspect.get("NetworkSettings", "Networks").values()
    expected = {"127.0.0.0/8"} | {
        str(ipaddress.ip_interface(f"{n['IPAddress']}/{n['IPPrefixLen']}").network)
        for n in networks
    }

    mynetworks = docker.exec_(postfix_service.name).with_command("postconf", "-h", "mynetworks").execute()

    assert set(mynetworks.replace(",", " ").split()) - {"[::1]/128"} == expected
