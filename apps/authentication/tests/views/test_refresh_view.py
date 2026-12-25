from django.urls import reverse
from rest_framework import status
from rest_framework_simplejwt.token_blacklist.models import OutstandingToken, BlacklistedToken
from rest_framework_simplejwt.tokens import RefreshToken
from apps.account.service import SessionService 
from rest_framework.test import APIRequestFactory
import pytest

from apps.authentication.tests.conftest import get_db_user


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
def test_refresh_view_succeeds(
    mocker,
    verified_user_data_to_create,
    get_db_user,
    get_request,
    api_client, 
    mock_app_cache_for_jwt_tokens,
    mock_rate_limit_redis,
    fake_ip_address
    ):

    mock_send_new_login_email = mocker.patch("apps.account.service.send_new_login_email_task.delay")
    data = verified_user_data_to_create
    user = get_db_user(data)

    jwt_app_cache = mock_app_cache_for_jwt_tokens
    rate_redis = mock_rate_limit_redis

    refresh_token = RefreshToken().for_user(user)
    refresh_token_str = str(refresh_token)
    
    url = reverse("token-refresh")
    request = get_request("token-refresh")

    request.META["REMOTE_ADDR"] = fake_ip_address

    session = SessionService().create_session(user.id, user.email, request, str(refresh_token))

    api_client.cookies["refresh_token"] = f"{str(session.id)}.{refresh_token_str}"

    response = api_client.post(url, content_type="application/json", HTTP_X_FORWARDED_FOR=fake_ip_address)

    assert response.status_code == status.HTTP_200_OK
    assert jwt_app_cache.zcard(f"revoked_sessions") == 0

    outstanding_refresh_token = OutstandingToken.objects.filter(jti=refresh_token["jti"])
    assert BlacklistedToken.objects.filter(token=outstanding_refresh_token.first().id).exists() == False

    key = f"ratelimit:refresh:ip:{fake_ip_address}"
    token_int = int(float(rate_redis.hget(key, "tokens")))

    assert token_int == 9

    data = response.json()

    assert data["status"] == "success"
    assert data["data"]["access_token"] is not None


@pytest.mark.django_db
def test_refresh_view_fails_invalid_refresh_token(
    mocker,
    verified_user_data_to_create,
    get_db_user,
    get_request,
    api_client, 
    mock_app_cache_for_jwt_tokens,
    mock_rate_limit_redis,
    fake_ip_address
    ):

    mock_send_new_login_email = mocker.patch("apps.account.service.send_new_login_email_task.delay")

    data= verified_user_data_to_create
    user = get_db_user(data)

    jwt_app_cache = mock_app_cache_for_jwt_tokens
    rate_redis = mock_rate_limit_redis

    refresh_token = RefreshToken().for_user(user)
    refresh_token_str = str(refresh_token)
    
    url = reverse("token-refresh")
    request = get_request("token-refresh")

    request.META["REMOTE_ADDR"] = fake_ip_address

    session = SessionService().create_session(user.id, user.email, request, str(refresh_token))

    api_client.cookies["refresh_token"] = f"{str(session.id)}.{refresh_token_str}" + "1"

    response = api_client.post(url, content_type="application/json", HTTP_X_FORWARDED_FOR=fake_ip_address)

    assert response.status_code == status.HTTP_400_BAD_REQUEST

    key = f"ratelimit:refresh:ip:{fake_ip_address}"
    token_int = int(float(rate_redis.hget(key, "tokens"))) 
    assert token_int == 9

    data = response.json()
    assert data["status"] == "error"


@pytest.mark.django_db
def test_refresh_view_fails_session_revoked(
    mocker,
    verified_user_data_to_create,
    get_db_user,
    get_request,
    api_client, 
    mock_app_cache_for_jwt_tokens,
    mock_rate_limit_redis,
    fake_ip_address
    ):

    mock_send_new_login_email = mocker.patch("apps.account.service.send_new_login_email_task.delay")

    data = verified_user_data_to_create
    user = get_db_user(data)

    jwt_app_cache = mock_app_cache_for_jwt_tokens
    rate_redis = mock_rate_limit_redis

    refresh_token = RefreshToken().for_user(user)
    refresh_token_str = str(refresh_token)
    
    url = reverse("token-refresh")
    
    request = get_request("token-refresh")

    request.META["REMOTE_ADDR"] = fake_ip_address

    session = SessionService().create_session(user.id, user.email, request, refresh_token_str)
    SessionService().revoke_session_for_service(str(session.id))

    api_client.cookies["refresh_token"] = f"{str(session.id)}.{refresh_token_str}"

    response = api_client.post(url, content_type="application/json", HTTP_X_FORWARDED_FOR=fake_ip_address)

    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert jwt_app_cache.zcard(f"revoked_sessions") is not None 
    assert SessionService().get_session_model().objects.filter(id=session.id).first().is_revoked == True
    

    key = f"ratelimit:refresh:ip:{fake_ip_address}"
    token_int = int(float(rate_redis.hget(key, "tokens")))
    assert token_int == 9

    data = response.json()
    assert data["status"] == "error"


@pytest.mark.django_db
def test_refresh_view_fails_too_many_attempts(
    mocker,
    verified_user_data_to_create,
    get_db_user,
    get_request,
    api_client, 
    mock_app_cache_for_jwt_tokens,
    mock_rate_limit_redis,
    fake_ip_address
    ):

    mock_send_new_login_email = mocker.patch("apps.account.service.send_new_login_email_task.delay")

    data = verified_user_data_to_create
    user = get_db_user(data)
    jwt_app_cache = mock_app_cache_for_jwt_tokens
    rate_redis = mock_rate_limit_redis

    refresh_token = RefreshToken().for_user(user)
    refresh_token_str = str(refresh_token)
    
    url = reverse("token-refresh")
    
    request = get_request("token-refresh")

    request.META["REMOTE_ADDR"] = fake_ip_address

    session = SessionService().create_session(user.id, user.email, request, str(refresh_token))
    api_client.cookies["refresh_token"] = f"{str(session.id)}.{refresh_token_str}"

    response_1 = api_client.post(url, content_type="application/json", HTTP_X_FORWARDED_FOR=fake_ip_address)
    assert response_1.status_code == status.HTTP_200_OK

    assert jwt_app_cache.zcard(f"revoked_sessions") == 0

    assert SessionService().get_session_model().objects.filter(id=session.id).first().is_revoked == False

    key = f"ratelimit:refresh:ip:{fake_ip_address}"
    token_int = int(float(rate_redis.hget(key, "tokens")))

    assert token_int == 9

    data = response_1.json()
    assert data["status"] == "success"

    for _ in range(8):
        api_client.post(url, content_type="application/json", HTTP_X_FORWARDED_FOR=fake_ip_address)

    response_2 = api_client.post(url, content_type="application/json", HTTP_X_FORWARDED_FOR=fake_ip_address)

    assert response_2.status_code == status.HTTP_200_OK
    token_int = int(float(rate_redis.hget(key, "tokens")))
    assert token_int == 0

    response_3 = api_client.post(url, content_type="application/json", HTTP_X_FORWARDED_FOR=fake_ip_address)
    assert response_3.status_code == status.HTTP_429_TOO_MANY_REQUESTS
    token_int = int(float(rate_redis.hget(key, "tokens")))
    assert token_int == 0