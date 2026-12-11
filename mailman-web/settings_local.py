import os

from settings import TEMPLATES

# settings imports this file last, so its TEMPLATES are already defined.
TEMPLATES[0]['DIRS'] = ['/opt/mailman-web/templates']

DEBUG = False

LANGUAGE_CODE = 'fr-ca'

MAILMAN_WEB_SOCIAL_AUTH = []

# OpenID Connect sign-in, only for installations that provide a provider.
if os.environ.get('OIDC_SERVER_URL'):
    MAILMAN_WEB_SOCIAL_AUTH = ['allauth.socialaccount.providers.openid_connect']
    SOCIALACCOUNT_PROVIDERS = {
        'openid_connect': {
            'OAUTH_PKCE_ENABLED': True,
            'APPS': [{
                'provider_id': 'oidc',
                'name': os.environ.get('OIDC_NAME', 'OpenID Connect'),
                'client_id': os.environ['OIDC_CLIENT_ID'],
                'secret': os.environ['OIDC_CLIENT_SECRET'],
                'settings': {'server_url': os.environ['OIDC_SERVER_URL']},
            }],
        },
    }
    # Links sign-ins to existing accounts by email: the provider must verify emails.
    SOCIALACCOUNT_EMAIL_AUTHENTICATION = True
    SOCIALACCOUNT_EMAIL_AUTHENTICATION_AUTO_CONNECT = True
    # Sign-in links go straight to the provider; local accounts sign in at /accounts/login/.
    ROOT_URLCONF = 'urls_local'
    LOGIN_URL = 'sso_login'
    SOCIALACCOUNT_LOGIN_ON_GET = True
    # Signing out of the lists also signs out of the provider, when it has a logout URL.
    if os.environ.get('OIDC_LOGOUT_URL'):
        ACCOUNT_LOGOUT_REDIRECT_URL = os.environ['OIDC_LOGOUT_URL']

SERVE_FROM_DOMAIN = os.environ.get('SERVE_FROM_DOMAIN', 'localhost')

DEFAULT_FROM_EMAIL = 'mailman@' + SERVE_FROM_DOMAIN

ALLOWED_HOSTS = [
    'taralists-mailman-web',
    'taralists-nginx',
    SERVE_FROM_DOMAIN,
    *filter(None, os.environ.get('DJANGO_ALLOWED_HOSTS', '').split(',')),
]

# Core fetches templates from this URL; the default host "mailman-web" isn't in ALLOWED_HOSTS.
POSTORIUS_TEMPLATE_BASE_URL = 'http://taralists-mailman-web:8000'
