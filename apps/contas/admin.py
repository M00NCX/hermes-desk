from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin
from django import forms
from .models import Empresa, Usuario, Setor
from .emails import enviar_convite


# Cria (se ainda não existir) a conta de acesso da empresa e envia o convite por e-mail
def enviar_acesso_empresa(request, empresa):
    usuario = Usuario.objects.filter(empresa=empresa, tipo=Usuario.Tipo.EMPRESA).first()
    if usuario is None:
        usuario = Usuario.objects.create_user(
            email=empresa.email,
            nome=empresa.nome,
            telefone=empresa.telefone,
            tipo=Usuario.Tipo.EMPRESA,
            empresa=empresa,
        )
    if usuario.conta_finalizada:
        return False
    enviar_convite(request, usuario)
    return True


class EmpresaAdmin(admin.ModelAdmin):
    class EmpresaAdminForm(forms.ModelForm):
        class Meta:
            model = Empresa
            fields = "__all__"
            widgets = {
                "cnpj": forms.TextInput(attrs={"placeholder": "00.000.000/0000-00"}),
                "telefone": forms.TextInput(attrs={"placeholder": "(00) 00000-0000"}),
            }

        class Media:
            js = ("admin/js/empresa_masks.js",)

    form = EmpresaAdminForm
    list_display = ("nome", "cnpj", "email", "telefone", "ativa", "data_cadastro")
    list_filter = ("ativa",)
    search_fields = ("nome", "cnpj", "email")
    actions = ["reenviar_acesso"]

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if not change:
            enviar_acesso_empresa(request, obj)
            self.message_user(request, f"Acesso enviado para {obj.email}.", messages.SUCCESS)

    @admin.action(description="Enviar/reenviar acesso por e-mail")
    def reenviar_acesso(self, request, queryset):
        enviados = sum(enviar_acesso_empresa(request, empresa) for empresa in queryset)
        self.message_user(request, f"{enviados} convite(s) enviado(s). Empresas que já finalizaram a conta foram ignoradas.")


class UsuarioAdmin(UserAdmin):
    model = Usuario
    ordering = ("email",)
    list_display = ("email", "nome", "tipo", "setor", "empresa", "is_active")
    list_filter = ("tipo", "setor", "empresa", "is_active")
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

class SetorAdmin(admin.ModelAdmin):
    list_display = ("nome", "empresa", "ativo")
    search_fields = ("nome", "empresa__nome")
    list_filter = ("ativo", "empresa")

admin.site.register(Empresa, EmpresaAdmin)
admin.site.register(Usuario, UsuarioAdmin)
admin.site.register(Setor, SetorAdmin)
