from core.schema import (
                            PAGINATION_DICT, 
                            get_error_schema,
                            get_global_error_inline_serializer, 
                            get_global_inline_serializer, 
                            get_succes_schema, edit_response,
                            ERROR_RESPONSE_SCHEMA_FOR_400,
                            ERROR_RESPONSE_SCHEMA
                            )
from drf_spectacular.utils import OpenApiResponse, OpenApiExample, extend_schema, OpenApiParameter
from rest_framework import serializers

# 1. Shape - even if you don't want a real serializer, you need this for Swagger to render
RESPONSE = get_global_inline_serializer()



# SUCCESS EXAMPLE

session_data_example = {
    "id": "a1b2c3d4-1234-5678-90ab-cdef12345678",
    "user_id": "htb2c3d4-1234-5678-90ab-cdef12345654",
    "device_name": "Samsung Galaxy Note S25",
    "device_type": "mobile",
    "os": "Andriod 17",
    "browser": "chrome",
    "ip_address": "198.3.56.1",
    "location": "Lagos Nigeria",
    "last_updated": "2026-12-24T09:00:00Z",
    "is_revoked": False
},


REVOKE_SESSION_RESPONSE_EXAMPLE_200 = edit_response(get_succes_schema(200), message="Session revoked successfully")
LOGOUT_ALL_RESPONSE_EXAMPLE_200 = edit_response(get_succes_schema(200), message="Successfully logged out from every other device")



SESSION_LIST_EXAMPLE = edit_response(
    get_succes_schema(200), 
    message="", 
    data= {
            "sessions": [session_data_example,]
        },
    pagination_dict={}
    )

# ERROR EXAMPLES
ERROR_400_EXAMPLE = get_error_schema(400)

ERROR_401_EXAMPLE = get_error_schema(401)


# The actual decorators for each view
list_sessions_schema = extend_schema(
    summary="Get all sessions",
    description="Get all the sessions for a specific user",
    auth=[{"bearerAuth":[], "refreshCookieAuth": []}],
    responses={
        200: OpenApiResponse(
            description="",
            response=RESPONSE,
            examples=[OpenApiExample("Success", value=SESSION_LIST_EXAMPLE)],
        ),
        401: OpenApiResponse(
            description="Unauthorized",
            response=ERROR_RESPONSE_SCHEMA,
            examples=[OpenApiExample("Unauthorized", value=ERROR_401_EXAMPLE)],
        ),
        404: OpenApiResponse(
            description="Not found",
            response=ERROR_RESPONSE_SCHEMA,
            examples=[
                OpenApiExample("Refresh token not found in the request", value=edit_response(get_error_schema(404), message="Refresh token not found in the request")),
            ],
        ),
        500: OpenApiResponse(
            description="Internal server error",
            response=ERROR_RESPONSE_SCHEMA,
            examples=[
                OpenApiExample("Internal server error", value=get_error_schema(500)), 
            ],
        ),
    },
)

revoke_a_session_schema = extend_schema(
    summary="Revoke a session",
    auth=[{"bearerAuth":[]}],
    description="Marks the session as revoked, preventing new access token from been created with that session's refresh token",
    # parameters=[
    #     OpenApiParameter(name="session_id", type=str, location=OpenApiParameter.PATH),
    # ],
    responses={
        200: OpenApiResponse(
            description="",
            response=RESPONSE,
            examples=[OpenApiExample("Success", value=REVOKE_SESSION_RESPONSE_EXAMPLE_200)],
        ),
        400: OpenApiResponse(
            description="Validation error",
            response=ERROR_RESPONSE_SCHEMA_FOR_400,
            examples=[OpenApiExample("Validation Error", value=ERROR_400_EXAMPLE)],
        ),
        401: OpenApiResponse(
            description="Unauthorized",
            response=ERROR_RESPONSE_SCHEMA,
            examples=[OpenApiExample("Unauthorized", value=ERROR_401_EXAMPLE)],
        ),
        404: OpenApiResponse(
            description="Not found",
            response=ERROR_RESPONSE_SCHEMA,
            examples=[
                OpenApiExample("Session not found", value=edit_response(get_error_schema(404), message="Session not found")),
            ],
        ),
        409: OpenApiResponse(
            description="Conflict error",
            response=ERROR_RESPONSE_SCHEMA,
            examples=[
                OpenApiExample("Session already revoked or expired", value=edit_response(get_error_schema(409), message="Session already revoked or expired")), 
            ],
        ),
        500: OpenApiResponse(
            description="Internal server error",
            response=ERROR_RESPONSE_SCHEMA,
            examples=[
                OpenApiExample("Internal server error", value=get_error_schema(500)), 
            ],
        ),
    },
)

log_out_all_schema = extend_schema(
    summary="Log out from every other device",
    auth=[{"bearerAuth":[], "refreshCookieAuth": []}],
    responses={
        200: OpenApiResponse(
            description="Successfully logged out from every other device",
            response=RESPONSE,
            examples=[OpenApiExample("Success", value=LOGOUT_ALL_RESPONSE_EXAMPLE_200)],
        ),
        400: OpenApiResponse(
            description="Validation error",
            response=ERROR_RESPONSE_SCHEMA_FOR_400,
            examples=[OpenApiExample("Validation Error", value=ERROR_400_EXAMPLE)],
        ),
        401: OpenApiResponse(
            description="Unauthorized",
            response=ERROR_RESPONSE_SCHEMA,
            examples=[OpenApiExample("Unauthorized", value=ERROR_401_EXAMPLE)],
        ),
        404: OpenApiResponse(
            description="Not found",
            response=ERROR_RESPONSE_SCHEMA,
            examples=[
                OpenApiExample("Refresh token not found in the request", value=edit_response(get_error_schema(404), message="Refresh token not found in the request")),
                OpenApiExample("No other sessions found", value=edit_response(get_error_schema(404), message="No other session found. You are only logged in on this device")),
            ],
        ),
        500: OpenApiResponse(
            description="Internal server error",
            response=ERROR_RESPONSE_SCHEMA,
            examples=[
                OpenApiExample("Internal server error", value=get_error_schema(500)), 
            ],
        ),
    },
)
