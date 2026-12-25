from drf_spectacular.extensions import OpenApiAuthenticationExtension


class RevocableJWTAuthentication(OpenApiAuthenticationExtension):
    """ This help check if access token is revoked alongside the normal JWTAuthentication flow"""

    target_class = "apps.authentication.services.access_token.custom_authentication.RevocableJwtAuthentication"
    name = "BearerAuth"

    def get_security_definition(self, auto_schema):
        return {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
        }
