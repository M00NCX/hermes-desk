from django import forms
from django.contrib.auth.forms import AuthenticationForm, SetPasswordForm
from .models import Usuario, Setor, telefone_validator


# Login padrão do Django + bloqueio de empresas desativadas no admin
class LoginForm(AuthenticationForm):
    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if user.empresa and not user.empresa.ativa:
            raise forms.ValidationError("O acesso desta empresa está desativado.", code="inactive")


# Formulário usado pela empresa para cadastrar/editar seus funcionários
class FuncionarioForm(forms.ModelForm):
    class Meta:
        model = Usuario
        fields = ['nome', 'email', 'setor', 'telefone']

    def __init__(self, empresa, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['setor'].required = True
        self.fields['setor'].queryset = Setor.objects.filter(
            empresa=empresa, ativo=True
        ).order_by('nome')
        # Depois de criada a conta, o e-mail (login) não muda
        if self.instance.pk:
            self.fields['email'].disabled = True


class EditarFuncionarioForm(FuncionarioForm):
    class Meta(FuncionarioForm.Meta):
        fields = FuncionarioForm.Meta.fields + ['is_active']
        labels = {'is_active': 'Conta ativa'}


# Tela do link "finalize sua conta": o usuário confirma o telefone e define a senha
class FinalizarContaForm(SetPasswordForm):
    telefone = forms.CharField(
        label="Telefone", max_length=15, required=False,
        validators=[telefone_validator],
        help_text="Formato (XX) XXXXX-XXXX",
    )

    field_order = ['telefone', 'new_password1', 'new_password2']

    def __init__(self, user, *args, **kwargs):
        super().__init__(user, *args, **kwargs)
        self.fields['telefone'].initial = user.telefone

    def save(self, commit=True):
        self.user.telefone = self.cleaned_data['telefone'] or None
        return super().save(commit)


class SetorForm(forms.ModelForm):
    class Meta:
        model = Setor
        fields = ['nome']

class PerfilForm(forms.ModelForm):
    
    telefone = forms.CharField(
        label="Telefone",
        max_length=15,
        required=False,
        validators=[telefone_validator],
    )
    class Meta:
        model = Usuario
        fields = ['nome', 'telefone']
