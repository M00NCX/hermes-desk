from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import Empresa, Usuario

class UsuarioAdmin(admin.ModelAdmin):
    model = Usuario
    ordering = ("email",)
    list_display = ("email", "nome", "tipo", "setor", "empresa", "is_staff", "is_active")
    list_filter = ("tipo", "setor", "is_staff", "is_active")
    search_fields = ("email", "nome")

admin.site.register(Empresa)
admin.site.register(Usuario, UsuarioAdmin)