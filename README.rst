TaraLists
=========

.. image:: https://github.com/taradix/taralists/actions/workflows/test.yml/badge.svg
   :target: https://github.com/taradix/taralists/actions/workflows/test.yml
   :alt: Test

Mailing lists with web archives and subscription management.

Setup
-----

Copy ``.env.example`` to ``.env`` and fill in the values:

.. code-block:: text

    cp .env.example .env

Issue the first certificate, as described in `taracert
<https://github.com/taradix/taracert#first-certificate>`_.

Deploy:

.. code-block:: text

    make deploy

Configure taramail to relay mail for the lists domain to the taralists
postfix service:

.. code-block:: text

    taramail post_domain --relay-all-recipients lists.taram.ca
    taramail post_transport lists.taram.ca '[taralists-postfix]:25'

Backups
-------

`Borgmatic <https://torsion.org/borgmatic/>`_ backs up the mailman database
and mailman-core's data, without its logs.

It backs up before every upgrade, before mailman migrates its database, and
every night at ``BORGMATIC_HOUR`` (01:00 by default) in ``TZ``, to the
``borgmatic-repository`` volume and, in production, to two other hosts. It
keeps archives for 7 days, 4 weeks and 6 months. They're encrypted with
``BORG_PASSPHRASE``, so keep a copy of it, and of ``.env``, somewhere safe.

To restore, stop mailman, restore the database and mailman-core's data, then
start mailman again:

.. code-block:: text

    docker compose stop postfix mailman-web mailman-core
    docker compose exec borgmatic borgmatic restore --archive latest
    docker compose run --rm --no-deps \
        --volume mailman-core-data:/backup/mailman-core \
        --entrypoint borgmatic borgmatic \
        extract --archive latest --path backup/mailman-core --destination /
    docker compose start mailman-core mailman-web postfix

OpenID Connect sign-in
----------------------

Optionally, users can sign in through an OpenID Connect provider, such as
Keycloak, alongside local accounts. Give mailman-web these variables, in a
compose override like ``compose.prod.yml``:

- ``OIDC_SERVER_URL``: the issuer, e.g.
  ``https://id.example.com/realms/example``. Leave unset to disable.
- ``OIDC_CLIENT_ID`` and ``OIDC_CLIENT_SECRET``: a confidential client.
- ``OIDC_NAME``: the button label, ``OpenID Connect`` by default.
- ``OIDC_LOGOUT_URL``: optional, the provider's logout URL, where signing out
  of the lists also signs out of the provider.

Register this redirect URI with the client:

.. code-block:: text

    https://<SERVER_HOSTNAME>/accounts/oidc/oidc/login/callback/

For signing out of the provider to also sign out of the lists, register this
front-channel logout URL with the client:

.. code-block:: text

    https://<SERVER_HOSTNAME>/accounts/sso/logout/

Sign-in links then go straight to the provider. Local accounts, such as the
admin, still sign in at ``https://<SERVER_HOSTNAME>/accounts/login/``.

Sign-ins link to existing accounts by email, so the provider must verify
email addresses.


Contributing
------------

See `how to contribute <https://github.com/taradix/.github/blob/main/docs/CONTRIBUTING.md>`_.
