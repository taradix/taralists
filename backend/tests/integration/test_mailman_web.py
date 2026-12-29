"""Integration tests for the mailman-web service."""

import json
import urllib.error
import urllib.request
from email.message import EmailMessage
from subprocess import CalledProcessError

from pytest_xdocker.docker import docker
from pytest_xdocker.retry import retry


def _hyperkitty_api(mailman_core_service, path, *curl_args, token=None, stdin=None):
    """Call HyperKitty's mailman API from mailman-core, the only address it accepts."""
    command = docker.exec_(mailman_core_service.name)
    if stdin is not None:
        command = command.with_interactive()
    if token:
        curl_args = ("--header", f"Authorization: Token {token}", *curl_args)
    command = command.with_command(
        "curl",
        "--silent",
        "--write-out",
        r"\n%{http_code}",
        *curl_args,
        f"http://taralists-mailman-web:8000/hyperkitty/api/mailman/{path}",
    )
    output = retry(command.execute, input=stdin).catching(CalledProcessError)
    content, _, status = output.rpartition("\n")
    return int(status), content


def test_mailman_web_http(mailman_web_service):
    """Mailman-web should respond to HTTP requests on port 8000."""
    def connect():
        # By IP, with a Host that ALLOWED_HOSTS accepts.
        req = urllib.request.Request(
            f"http://{mailman_web_service.ip}:8000/hyperkitty/", headers={"Host": "taralists-mailman-web"}
        )
        with urllib.request.urlopen(req) as resp:
            return resp.status

    status = retry(connect).catching(urllib.error.URLError)
    assert status == 200


def test_mailman_web_requires_auth(mailman_core_service, mailman_web_service, compose_env):
    """HyperKitty archiver API should reject requests without auth."""
    status, _ = _hyperkitty_api(mailman_core_service, f"urls?mlist=test@{compose_env['SERVER_HOSTNAME']}")
    assert status == 401


def test_mailman_web_urls(mailman_core_service, mailman_web_service, compose_env):
    """HyperKitty should return an archive URL for a mailing list."""
    status, content = _hyperkitty_api(
        mailman_core_service,
        f"urls?mlist=test@{compose_env['SERVER_HOSTNAME']}",
        token=compose_env["HYPERKITTY_API_KEY"],
    )
    assert status == 200
    assert "url" in json.loads(content)


def test_mailman_web_archive(mailman_core_service, mailman_web_service, compose_env):
    """HyperKitty should archive a message posted from mailman-core, as Mailman does."""
    msg = EmailMessage()
    msg["Subject"] = "Integration test"
    msg["From"] = f"sender@{compose_env['SERVER_HOSTNAME']}"
    msg["To"] = f"test@{compose_env['SERVER_HOSTNAME']}"
    msg["Message-ID"] = f"<test-archive-001@{compose_env['SERVER_HOSTNAME']}>"
    msg["Date"] = "Thu, 17 Apr 2026 00:00:00 +0000"
    msg.set_content("Integration test message body.")

    status, content = _hyperkitty_api(
        mailman_core_service,
        "archive",
        "--form-string",
        f"mlist=test@{compose_env['SERVER_HOSTNAME']}",
        "--form",
        "message=@-;filename=message.txt",
        token=compose_env["HYPERKITTY_API_KEY"],
        stdin=msg.as_string(),
    )
    assert status == 200
    assert "url" in json.loads(content)


def _django_shell(mailman_web_service, code, **env):
    """Run Python in mailman-web's Django shell, with extra environment variables."""
    command = docker.exec_(mailman_web_service.name)
    for name, value in env.items():
        command = command.with_env(name, value)
    return command.with_command("python3", "/opt/mailman-web/manage.py", "shell", "-c", code).execute()


_PROVIDERS = (
    "from allauth.socialaccount.adapter import get_adapter; "
    "print([p.name for p in get_adapter().list_providers(None)])"
)


_OIDC_ENV = {
    "OIDC_NAME": "Test",
    "OIDC_SERVER_URL": "https://id.test.local/realms/test",
    "OIDC_CLIENT_ID": "lists",
    "OIDC_CLIENT_SECRET": "test",
}

_LOGIN_URL = "from django.conf import settings; from django.urls import reverse; print(reverse(settings.LOGIN_URL))"


def test_mailman_web_oidc_disabled(mailman_web_service):
    """Without OIDC_SERVER_URL, sign-in should offer no OpenID Connect provider."""
    assert _django_shell(mailman_web_service, _PROVIDERS).strip() == "[]"


def test_mailman_web_oidc_disabled_login_url(mailman_web_service):
    """Without OIDC_SERVER_URL, sign-in links should lead to the local login form."""
    assert _django_shell(mailman_web_service, _LOGIN_URL).strip() == "/accounts/login/"


def test_mailman_web_oidc_enabled(mailman_web_service):
    """With OIDC_SERVER_URL, sign-in should offer the named OpenID Connect provider."""
    assert _django_shell(mailman_web_service, _PROVIDERS, **_OIDC_ENV).strip() == "['Test']"


def test_mailman_web_oidc_enabled_login_url(mailman_web_service):
    """With OIDC_SERVER_URL, sign-in links should lead to the provider, keeping next."""
    output = _django_shell(
        mailman_web_service,
        _LOGIN_URL + "; "
        "from django.test import Client; "
        "response = Client(HTTP_HOST='taralists-mailman-web').get('/accounts/sso/?next=/postorius/lists/'); "
        "print(response.status_code, response['Location'])",
        **_OIDC_ENV,
    )
    assert output.splitlines() == ["/accounts/sso/", "302 /accounts/oidc/oidc/login/?next=/postorius/lists/"]


def test_mailman_web_oidc_enabled_login_button(mailman_web_service):
    """With OIDC_SERVER_URL, the local login form should label the provider's button, without its missing image."""
    output = _django_shell(
        mailman_web_service,
        "from django.test import Client; "
        "print(Client(HTTP_HOST='taralists-mailman-web').get('/accounts/login/').content.decode())",
        **_OIDC_ENV,
    )
    assert "Connexion via Test" in output
    assert "img/login/oidc.png" not in output


def test_mailman_web_admin_email_verified(mailman_web_service, compose_env):
    """The admin's email should be verified, so signing in by email keeps its password."""
    output = _django_shell(
        mailman_web_service,
        "from allauth.account.models import EmailAddress; "
        f"print(EmailAddress.objects.get(email='{compose_env['MAILMAN_ADMIN_EMAIL']}').verified)",
    )
    assert output.strip() == "True"


def test_mailman_web_oidc_frontchannel_logout(mailman_web_service, compose_env):
    """The provider's logout page should sign out of the lists from a frame."""
    output = _django_shell(
        mailman_web_service,
        "from django.contrib.auth import get_user_model; from django.test import Client; "
        "client = Client(HTTP_HOST='taralists-mailman-web'); "
        f"client.force_login(get_user_model().objects.get(username='{compose_env['MAILMAN_ADMIN_USER']}')); "
        "response = client.get('/accounts/sso/logout/?iss=x&sid=y'); "
        "print(response.status_code, response.has_header('X-Frame-Options'), '_auth_user_id' in client.session)",
        **_OIDC_ENV,
    )
    assert output.strip() == "200 False False"


def test_mailman_web_oidc_logout_redirect(mailman_web_service, compose_env):
    """With OIDC_LOGOUT_URL, signing out of the lists should continue to the provider's logout."""
    output = _django_shell(
        mailman_web_service,
        "from django.contrib.auth import get_user_model; from django.test import Client; "
        "client = Client(HTTP_HOST='taralists-mailman-web'); "
        f"client.force_login(get_user_model().objects.get(username='{compose_env['MAILMAN_ADMIN_USER']}')); "
        "response = client.post('/accounts/logout/'); "
        "print(response.status_code, response['Location'])",
        OIDC_LOGOUT_URL="https://id.test.local/logout",
        **_OIDC_ENV,
    )
    assert output.strip() == "302 https://id.test.local/logout"
