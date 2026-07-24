from django.contrib import admin
from .models import ConfigSite


@admin.register(ConfigSite)
class ConfigSiteAdmin(admin.ModelAdmin):
    fieldsets = (
        ('Identidade', {'fields': ('nome', 'slogan', 'logo', 'sobre')}),
        ('Contato', {'fields': ('telefone', 'whatsapp', 'email', 'endereco', 'horario', 'maps_url')}),
        ('Redes sociais', {'fields': ('instagram', 'facebook')}),
    )

    def has_add_permission(self, request):
        # Singleton: nunca permite criar um segundo registro
        return not ConfigSite.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False
