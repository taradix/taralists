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
