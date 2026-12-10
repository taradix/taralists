#!/usr/bin/env python3
import os
import sys
from mailmanclient import Client

domain = os.environ.get('SERVE_FROM_DOMAIN', '')
if not domain:
    raise SystemExit('SERVE_FROM_DOMAIN is not set')

client = Client(
    os.environ.get('MAILMAN_REST_API_URL', 'http://mailman-core:8001/3.1/'),
    os.environ.get('MAILMAN_REST_USER', 'restadmin'),
    os.environ['MAILMAN_REST_PASSWORD'],
)

if domain not in [d.mail_host for d in client.domains]:
    client.create_domain(domain)
    print('Domain {} created'.format(domain))
else:
    print('Domain {} already exists'.format(domain))

# The operator configured the admin's email, so it is verified: otherwise
# signing in by email through OpenID Connect would wipe the admin's password.
admin_user = os.environ.get('MAILMAN_ADMIN_USER')
if admin_user:
    import django
    sys.path.insert(0, '/opt/mailman-web')
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'settings')
    django.setup()
    from allauth.account.models import EmailAddress
    from django.contrib.auth import get_user_model

    user = get_user_model().objects.get(username=admin_user)
    EmailAddress.objects.update_or_create(
        user=user, email=user.email, defaults={'verified': True, 'primary': True},
    )
    print('Email {} verified for {}'.format(user.email, admin_user))
