from django import forms
from .models import Empresa, Usuario

class UsuarioForm(forms.ModelForm):
    class Meta:
        model = Usuario
        fields = ['nome', 'setor', 'telefone', 'email', 'empresa', 'tipo']

class EmpresaForm(forms.ModelForm):
    class Meta:
        model = Empresa
        fields = ['nome', 'cnpj', 'email', 'telefone', 'tipo_unidade', 'matriz']