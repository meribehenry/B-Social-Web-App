from django.urls import reverse
from rest_framework import status
from apps.authentication.services.b_social_auth import BSocialAuthService
from apps.authentication.models import UserToken
from datetime import datetime, timezone, timedelta
from apps.account.service import SessionService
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
def test_b_social_auth_service_verify_otp_for_registration_succeeds(mocker, unverified_user_data_to_create, get_db_user, get_request):
    mock_send_welcome_email = mocker.patch("apps.authentication.services.b_social_auth.send_welcome_email.delay")
    mock_send_new_login_email = mocker.patch("apps.account.service.send_new_login_email_task.delay")


    data = unverified_user_data_to_create
    user = get_db_user(data)

    UserToken.objects.create(
            email=user.email, 
            purpose="REGISTRATION", 
            otp_hash=BSocialAuthService().hash_value("100100"),
            expires_at= datetime.now(timezone.utc) + timedelta(minutes=10)
        )

    data = {
        "email": "mia@gmail.com",
        "otp": "100100",
        "purpose": "REGISTRATION"
    }

    request = get_request("otp-verification", data=data)
    result, _ = BSocialAuthService().OTP_verification(request, data)

    assert isinstance(result, dict) == True
    assert result != {}

    result_user = result["data"].get("user")
    assert result["status_code"] == status.HTTP_200_OK
    assert result_user is not None
    assert result_user["profile"]["display_name"] == "Mia Bella"
    mock_send_welcome_email.assert_called_once()
    assert UserToken.objects.filter(email=user.email).first() == None
    assert result["data"]["access_token"] is not None
    assert result["data"]["refresh_token"] is not None
    assert SessionService().get_session_model().objects.count() == 1
    session = SessionService().get_session_model().objects.select_related("user").filter(user_id=result_user.get("id"))
    assert session.exists() 
    assert session.first().user.last_active == datetime.now(timezone.utc).date()
    assert mock_send_new_login_email.was_called_once()



@pytest.mark.django_db
def test_b_social_auth_service_verify_otp_for_registration_fails_due_to_invalid_otp(mocker, unverified_user_data_to_create, get_db_user, get_request):
    mock_send_welcome_email = mocker.patch("apps.authentication.services.b_social_auth.send_welcome_email.delay")

    data = unverified_user_data_to_create
    user = get_db_user(data)

    UserToken.objects.create(
            email=user.email, 
            purpose="REGISTRATION", 
            otp_hash=BSocialAuthService().hash_value("100100"),
            expires_at= datetime.now(timezone.utc) + timedelta(minutes=10)
        )

    data = {
        "email": "mia@gmail.com",
        "otp": "100105",
        "purpose": "REGISTRATION"
    }

    request = get_request("otp-verification", data=data)

    result, error = BSocialAuthService().OTP_verification(request, data)

    assert isinstance(error, dict) == True
    assert error != {}

    assert error["status_code"] == status.HTTP_422_UNPROCESSABLE_ENTITY
    assert error["message"] is not None
    mock_send_welcome_email.assert_not_called()
    assert UserToken.objects.filter(email=user.email).exists()
    assert UserToken.objects.filter(email=user.email).first().attempts == 1


@pytest.mark.django_db
def test_b_social_auth_service_verify_otp_fails_and_token_deleted_after_3_failed_attempts(mocker, unverified_user_data_to_create, get_db_user, get_request):
    # This is for all purpose
    mock_send_welcome_email = mocker.patch("apps.authentication.services.b_social_auth.send_welcome_email.delay")

    data = unverified_user_data_to_create
    user = get_db_user(data)


    UserToken.objects.create(
            email=user.email, 
            purpose="REGISTRATION",         
            otp_hash=BSocialAuthService().hash_value("100100"),
            expires_at= datetime.now(timezone.utc) + timedelta(minutes=10)
        )

    data = {
        "email": "mia@gmail.com",
        "otp": "100105",
        "purpose": "REGISTRATION"
    }

    request = get_request("otp-verification", data=data)

    _, error = BSocialAuthService().OTP_verification(request, data)

    assert isinstance(error, dict) == True
    assert error != {}
    assert error["status_code"] == status.HTTP_422_UNPROCESSABLE_ENTITY
    assert error["message"] is not None
    mock_send_welcome_email.assert_not_called()
    assert UserToken.objects.filter(email=user.email).exists()
    assert UserToken.objects.filter(email=user.email).first().attempts == 1

    _, error = BSocialAuthService().OTP_verification(request, data)
    assert UserToken.objects.filter(email=user.email).exists()
    assert UserToken.objects.filter(email=user.email).first().attempts == 2

    _, error = BSocialAuthService().OTP_verification(request, data)
    assert UserToken.objects.filter(email=user.email).exists()
    assert UserToken.objects.filter(email=user.email).first().attempts == 3

    _, error = BSocialAuthService().OTP_verification(request, data)
    assert UserToken.objects.filter(email=user.email).exists() == False


@pytest.mark.django_db
def test_b_social_auth_service_verify_otp_for_registration_fails_due_to_wrong_purpose(mocker, unverified_user_data_to_create, get_db_user, get_request):
    # This is for all purpose
    mock_send_welcome_email = mocker.patch("apps.authentication.services.b_social_auth.send_welcome_email.delay")

    data = unverified_user_data_to_create
    user = get_db_user(data)


    UserToken.objects.create(
            email=user.email, 
            purpose="REGISTRATION", 
            otp_hash=BSocialAuthService().hash_value("100100"),
            expires_at= datetime.now(timezone.utc) + timedelta(minutes=10)
        )

    data = {
        "email": "mia@gmail.com",
        "otp": "100100",
        "purpose": "PASSWORD_RESET"
    }

    request = get_request("otp-verification", data=data)

    _, error = BSocialAuthService().OTP_verification(request, data)

    assert isinstance(error, dict) == True
    assert error != {}

    assert error["status_code"] == status.HTTP_400_BAD_REQUEST
    assert error["message"] is not None
    mock_send_welcome_email.assert_not_called()
    assert UserToken.objects.filter(email=user.email).exists()


@pytest.mark.django_db
def test_b_social_auth_service_verify_otp_for_password_reset_succeeds(verified_user_data_to_create, get_db_user, get_request):

    data = verified_user_data_to_create
    user = get_db_user(data)

    
    UserToken.objects.create(
            email=user.email, 
            purpose="PASSWORD_RESET", 
            otp_hash=BSocialAuthService().hash_value("100100"),
            expires_at= datetime.now(timezone.utc) + timedelta(minutes=10)
        )

    data = {
        "email": "mia@gmail.com",
        "otp": "100100",
        "purpose": "PASSWORD_RESET"
    }

    request = get_request("otp-verification", data=data)

    result, _ = BSocialAuthService().OTP_verification(request, data)

    assert isinstance(result, dict) == True
    assert result != {}

    assert result["status_code"] == status.HTTP_200_OK
    assert result["data"]["reset_token"] is not None
    assert UserToken.objects.filter(email=user.email).exists()
    token = UserToken.objects.filter(email=user.email).first()
    assert token.attempts == 0
    assert token.otp_hash is None
    assert token.reset_token_hash is not None


@pytest.mark.django_db
def test_b_social_auth_service_verify_otp_fails_user_or_token_record_not_found(verified_user_data_to_create, get_db_user, get_request):

    data = verified_user_data_to_create
    user = get_db_user(data)

    
    UserToken.objects.create(
            email=user.email, 
            purpose="PASSWORD_RESET", 
            otp_hash=BSocialAuthService().hash_value("100100"),
            expires_at= datetime.now(timezone.utc) + timedelta(minutes=10)
        )

    data = {
        "email": "mia9@gmail.com",
        "otp": "100100",
        "purpose": "PASSWORD_RESET"
    }

    request = get_request("otp-verification", data=data)

    _, error = BSocialAuthService().OTP_verification(request, data)

    assert isinstance(error, dict) == True
    assert error != {}
    assert error["status_code"] == status.HTTP_400_BAD_REQUEST