from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.views import APIView


class BaseView(APIView):
    authentication_classes = [JWTAuthentication]