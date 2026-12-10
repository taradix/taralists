"""URLs of mailman-web, with the sign-in and sign-out URLs of the provider."""

from django.contrib.auth import logout
from django.http import HttpResponse
from django.urls import path
from django.views.decorators.clickjacking import xframe_options_exempt
from django.views.generic import RedirectView

from urls import urlpatterns as base_urlpatterns


@xframe_options_exempt
def frontchannel_logout(request):
    """Sign out when the provider does, from a frame in its logout page."""
    # shortcut: any site can frame this to sign a visitor out; check the sid if that becomes a problem.
    logout(request)
    return HttpResponse(headers={'Cache-Control': 'no-store'})


urlpatterns = [
    path(
        'accounts/sso/',
        RedirectView.as_view(pattern_name='openid_connect_login', query_string=True),
        {'provider_id': 'oidc'},
        name='sso_login',
    ),
    path('accounts/sso/logout/', frontchannel_logout, name='sso_logout'),
    *base_urlpatterns,
]
