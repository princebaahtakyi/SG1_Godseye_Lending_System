# core/apps.py

from django.apps import AppConfig


class CoreConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'core'
    verbose_name = "Lending Core"

    def ready(self):
        """
        Load signals when Django starts.
        The import must stay inside ready() to avoid circular imports.
        """
        from . import signals  # noqa