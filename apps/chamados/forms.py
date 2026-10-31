from django import forms
from django.utils import timezone
from .models import Chamado, Anexo, Mensagem
from apps.contas.models import Usuario

class ChamadoForm(forms.ModelForm):
    class Meta:
        model = Chamado
        fields = ['titulo', 'descricao', 'setor', 'tipo', 'prioridade', 'prazo']
        widgets = {
            'prazo': forms.DateInput(attrs={'type': 'date'})
        }
        
    def clean_prazo(self):
        prazo = self.cleaned_data.get('prazo')
        if prazo and prazo < timezone.localdate():
            raise forms.ValidationError("O prazo não pode ser anterior à data de hoje.")
        return prazo

class StatusChamadoForm(forms.ModelForm):
    class Meta:
        model = Chamado
        fields = ["status", "responsavel", "prioridade"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["responsavel"].queryset = Usuario.objects.filter(
            tipo="ATENDENTE",
            setor=self.instance.setor,
        )

class MensagemForm(forms.ModelForm):
    class Meta:
        model = Mensagem
        fields = ["mensagem"]

class AnexoForm(forms.ModelForm):
    class Meta:
        model = Anexo
        fields = ["arquivo"]