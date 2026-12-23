from django.urls import reverse
from rest_framework import status
from apps.authentication.services.b_social_auth import BSocialAuthService
from rest_framework.test import APIRequestFactory
from apps.account.service import SessionService
from datetime import datetime, timezone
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
def test_b_social_auth_service_login_succeeds(mocker, verified_user_data_to_create, get_db_user, get_request):
    mock_send_new_login_email = mocker.patch("apps.account.service.send_new_login_email_task.delay")

    data = verified_user_data_to_create
    _ = get_db_user(data)

    data = {
        "email": "mia@gmail.com",
        "password": "12345678$Mia",
    }

    request = get_request("login", data)

    result, _ = BSocialAuthService().login(request, data)
    
    assert isinstance(result, dict) == True
    assert result != {}

    user = result["data"].get("user")
    assert result["status_code"] == status.HTTP_200_OK
    assert user is not None
    assert user["profile"]["display_name"] == "Mia Bella"
    assert result["data"]["access_token"] is not None
    assert result["data"]["refresh_token"] is not None
    assert SessionService().get_session_model().objects.count() == 1
    session = SessionService().get_session_model().objects.select_related("user").filter(user_id=user.get("id"))
    assert session.exists() 
    assert session.first().user.last_active == datetime.now(timezone.utc).date()
    assert mock_send_new_login_email.was_called_once()



@pytest.mark.django_db
def test_b_social_auth_service_login_fails_if_email_does_not_exists_or_password_incorrect(get_request):

    data = {
        "email": "mia3@gmail.com",
        "password": "password1234$",
    }

    request = get_request("login", data)
    result, error = BSocialAuthService().login(request, data)
    
    assert isinstance(error, dict) == True
    assert SessionService().get_session_model().objects.count() == 0
    assert error != {}
    assert error["status_code"] == status.HTTP_401_UNAUTHORIZED
    assert error["message"] is not None
