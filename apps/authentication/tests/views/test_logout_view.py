from django.urls import reverse
from rest_framework import status
from rest_framework_simplejwt.token_blacklist.models import OutstandingToken, BlacklistedToken
from apps.authentication.models import RevokedAccessToken
from apps.account.service import SessionService
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.test import APIRequestFactory
import pytest


factory = APIRequestFactory()

@pytest.fixture
def get_request():
        
        def _make_request(url_name, data={}):
            request = factory.post(reverse(url_name), data, format="json")
            request.META["REMOTE_ADDR"]  = "127.0.0.1"
            request.META["HTTP_USER_AGENT"] = "pytest"
            
            return request
        return _make_request


@pytest.mark.django_db
def test_logout_view_succeeds(
    mocker,
    verified_user_data_to_create,
    get_db_user,
    get_request,
    api_client, 
    mock_app_cache_for_jwt_tokens,
    ):

    mock_send_new_login_email = mocker.patch("apps.account.service.send_new_login_email_task.delay")
    data = verified_user_data_to_create
    user = get_db_user(data)
    jwt_app_cache = mock_app_cache_for_jwt_tokens

    refresh_token = RefreshToken().for_user(user)
    refresh_token_str = str(refresh_token)
    access_token = refresh_token.access_token
    access_token_str = str(access_token) 

    request = get_request("logout")
    session = SessionService().create_session(user.id, user.email, request, str(refresh_token))

    api_client.cookies["refresh_token"] = f"{str(session.id)}.{refresh_token_str}"
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {access_token_str}")

    response = api_client.post(reverse("logout"), content_type="application/json")
    assert response.status_code == status.HTTP_200_OK

    assert jwt_app_cache.get(f"revoked_access:{access_token["jti"]}") == "1"
    assert jwt_app_cache.zcard(f"revoked_sessions") == 1

    outstanding_refresh_token = OutstandingToken.objects.filter(jti=refresh_token["jti"])
    assert BlacklistedToken.objects.filter(token=outstanding_refresh_token.first().id).exists() == True
    assert RevokedAccessToken.objects.filter(jti=access_token["jti"]).exists() == True
    assert SessionService().get_session_model().objects.filter(id=session.id).first().is_revoked == True
