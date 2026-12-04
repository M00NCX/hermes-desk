from django.contrib import admin
from .models import Notificacao

class NotificacaoAdmin(admin.ModelAdmin):
    list_display = ("usuario", "chamado", "lida", "data")
    ordering = ("-data",)
    list_filter = ("lida",)
    search_fields = ("mensagem", "usuario__email", "usuario__nome")
    readonly_fields = ("data",)
    autocomplete_fields = ("usuario", "chamado")


admin.site.register(Notificacao, NotificacaoAdmin)