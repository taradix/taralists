"""URLs of mailman-web, with a sign-in URL for LOGIN_URL, which takes no arguments."""

from django.urls import path
from django.views.generic import RedirectView

from urls import urlpatterns as base_urlpatterns

urlpatterns = [
    path(
        'accounts/sso/',
        RedirectView.as_view(pattern_name='openid_connect_login', query_string=True),
        {'provider_id': 'oidc'},
        name='sso_login',
    ),
    *base_urlpatterns,
]
