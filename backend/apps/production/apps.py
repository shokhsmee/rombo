from django.apps import AppConfig


class ProductionConfig(AppConfig):
    name = "apps.production"
    label = "production"
    verbose_name = "Ish doskasi (sex)"

    def ready(self):
        # a Loyiha entering production gets its naryad; projects never imports production (design D7)
        from apps.production.services import on_status
        from apps.projects.extensions import register_status_listener

        register_status_listener(on_status)
