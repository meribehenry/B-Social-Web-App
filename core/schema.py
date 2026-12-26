from drf_spectacular.utils import  inline_serializer
from rest_framework import serializers

# 1. Shape - even if you don't want a real serializer, you need this for Swagger to render
def get_global_inline_serializer(name="Global"):
    return inline_serializer(
        name= name,
        fields={
            "status_code": serializers.IntegerField(),
            "message": serializers.CharField(),
            "data": serializers.DictField(allow_null=True),
            "pagination": serializers.DictField(allow_null=True),
        }
    )

def get_global_error_inline_serializer(name="Global Error"):
    return inline_serializer(
        name= name,
        fields={
            "status_code": serializers.IntegerField(),
            "message": serializers.CharField(),
            "error": serializers.CharField(),
        }
    )

def get_error_inline_serializer_for_400(name="Error 400"):
    return inline_serializer(
        name= name,
        fields={
            "status_code": serializers.IntegerField(),
            "message": serializers.CharField(),
            "error": serializers.CharField(),
            "field_errors": serializers.DictField(allow_null=True),
        }
    )

ERROR_RESPONSE_SCHEMA = get_global_error_inline_serializer()
ERROR_RESPONSE_SCHEMA_FOR_400 = get_error_inline_serializer_for_400()

PAGINATION_DICT = {
        "next": "http://b-social-api.com/api/v1/posts?cursor=940i3ffmkmk3o3kekmg",
        "previous": "http://b-social-api.com/api/v1/posts?cursor=3jej32ffmkmk3o3kekmg",
        "has_next": True,
        "has_prev": True
    }


def get_error_schema(code: int) -> dict:
    ERROR_RESPONSES = {
        400: {
            "status": "error",
            "message": "Invaild request",
            "error": "Bad request",
            "field_errors": {}
        },
        401: {
            "status": "error",
            "message": "Authentication credentials were not provided",
            "error": "Unauthenticated error"
        },
        403: {
            "status": "error",
            "message": "You are not allowed to perform this action",
            "error": "Forbidden error"
        },
        404: {
            "status": "error",
            "message": "Resource not found",
            "error": "Not found error"
        },
        409: {
            "status": "error",
            "message": "Result already exist",
            "error": "Conflict error"
        },
        422: {
            "status": "error",
            "message": "Validation failed",
            "error": "Validation error",
            "field_errors": {}
        },
        500: {
            "status": "error",
            "message": "An unexpected error occured",
            "error": "Internal server error"
        }

    }

    return ERROR_RESPONSES[code]

def get_succes_schema(code: int) -> dict:
    SUCCESS_RESPONSES = {
        200: {
            "status": "success",
            "message": "Request processed successfully",
            "data": {},
            "pagination": PAGINATION_DICT
        },
        201: {
            "status": "success",
            "message": "Resource created",
            "data": {},
            "pagination": PAGINATION_DICT
        },
        202: {
            "status": "success",
            "message": "Accepted",
            "data": {},
            "pagination": PAGINATION_DICT
        }
    }

    return SUCCESS_RESPONSES[code]


def edit_response(response_dict:dict, message: str|None = None, data: dict|None = {}, pagination_dict: dict|None = {}) -> dict:
    if message is not None:
        response_dict["message"] = message

    if data is not None and response_dict["status"] != "error":
        response_dict["data"] = data

    if pagination_dict is not None and response_dict["status"] != "error":
        response_dict["pagination"] = pagination_dict

    return response_dict
