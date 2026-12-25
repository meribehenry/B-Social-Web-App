from django.apps import AppConfig


class AuthenticationConfig(AppConfig):
    name = 'apps.authentication'
    label = 'custom_auth'
    match_subclasses = True
    priority = 1

    def ready(self) -> None:
        import apps.authentication.schema   # noqa: F401
        return super().ready()
