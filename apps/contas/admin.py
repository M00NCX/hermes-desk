from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import Empresa, Usuario

class UsuarioAdmin(UserAdmin):
    model = Usuario
    ordering = ("email",)
    list_display = ("email", "nome", "tipo", "setor", "empresa", "is_staff", "is_active")
    list_filter = ("tipo", "setor", "is_staff", "is_active")
    search_fields = ("email", "nome")

    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Dados", {"fields": ("nome", "telefone", "tipo", "empresa", "setor")}),
        ("Permissões", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Datas", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": ("email", "nome", "tipo", "setor", "empresa", "password1", "password2"),
        }),
    )

admin.site.register(Empresa)
admin.site.register(Usuario, UsuarioAdmin)
