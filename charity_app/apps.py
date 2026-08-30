from django.apps import AppConfig


class CharityAppConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'charity_app'
    def ready(self):
        import charity_app.signals