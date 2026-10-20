from django import forms
from .models import Chamado, Anexo, Mensagem

class ChamadoForm(forms.ModelForm):
    class Meta:
        model = Chamado
        fields = ['titulo', 'descricao', 'setor', 'tipo', 'status', 'prioridade', 'prazo']
        widgets = {
            'prazo': forms.DateInput(attrs={'type': 'date'})
        }

# Só adicionei esses dois forms, mas ainda não implementei eles.

class MensagemForm(forms.ModelForm):
    class Meta:
        model = Mensagem
        fields = ["mensagem"]

class AnexoForm(forms.ModelForm):
    class Meta:
        model = Anexo
        fields = ["arquivo"]