from django import forms
from django.contrib.auth.hashers import UNUSABLE_PASSWORD_PREFIX
from django.utils import timezone
from .models import Chamado, Anexo, Mensagem, Servico
from apps.contas.models import Usuario, Setor


# Campo para enviar vários arquivos de uma vez (exemplo da documentação do Django)
class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True

class MultipleFileField(forms.FileField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", MultipleFileInput())
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        limpar_um_arquivo = super().clean
        if isinstance(data, (list, tuple)):
            return [limpar_um_arquivo(arquivo, initial) for arquivo in data]
        return [limpar_um_arquivo(data, initial)] if data else []


class ChamadoForm(forms.ModelForm):
    anexos = MultipleFileField(required=False, label="Anexos")

    class Meta:
        model = Chamado
        fields = ['setor', 'responsavel', 'servico', 'titulo', 'tipo', 'prioridade', 'descricao', 'prazo']
        widgets = {
            'prazo': forms.DateInput(attrs={'type': 'date'}),
            'descricao': forms.Textarea(attrs={'rows': 5}),
        }

    def __init__(self, usuario, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Só aparecem funcionários da mesma empresa, ativos e que já finalizaram a conta
        self.fields['responsavel'].queryset = (
            Usuario.objects.filter(empresa=usuario.empresa, tipo=Usuario.Tipo.FUNCIONARIO, is_active=True)
            .exclude(password__startswith=UNUSABLE_PASSWORD_PREFIX)
            .exclude(id=usuario.id)
            .order_by('nome')
        )

        self.usuario = usuario

        # Sem valor pré-selecionado: o usuário precisa escolher
        self.fields['tipo'].choices = [('', '---------')] + list(Chamado.Tipo.choices)
        self.fields['prioridade'].choices = [('', '---------')] + list(Chamado.Prioridade.choices)
        self.fields['tipo'].initial = ''
        self.fields['prioridade'].initial = ''

        # Setores da empresa do usuário
        self.fields['setor'].queryset = Setor.objects.filter(empresa=usuario.empresa, ativo=True).order_by('nome')

        # No carregamento inicial, mostra os serviços dos setores ativos da empresa.
        self.fields['servico'].queryset = Servico.objects.filter(
            setor__empresa=usuario.empresa,
            setor__ativo=True,
        ).order_by('nome')

        if self.is_bound:
            setor_id = self.data.get('setor')
        elif self.instance and self.instance.pk:
            setor_id = self.instance.setor_id
        else:
            setor_id = None

        if setor_id:
            self.fields['servico'].queryset = Servico.objects.filter(
                setor_id=setor_id,
                setor__empresa=usuario.empresa,
                setor__ativo=True,
            ).order_by('nome')

    # Dados usados pelo forms para filtrar funcionário e serviço pelo setor
    def dados_destino(self):
        usuarios = {}

        for usuario in self.fields['responsavel'].queryset:
            if usuario.setor_id:
                usuarios.setdefault(usuario.setor_id, []).append([usuario.id,usuario.nome])

        servicos = {}
        setores = Setor.objects.filter(empresa=self.usuario.empresa, ativo=True)

        for setor in setores:
            servicos[setor.id] = list(Servico.objects.filter(setor=setor).order_by('nome').values_list('id', 'nome'))

        return {'usuarios': usuarios, 'servicos': servicos}

    def clean_prazo(self):
        prazo = self.cleaned_data.get('prazo')
        if prazo and prazo < timezone.localdate():
            raise forms.ValidationError("O prazo não pode ser anterior à data de hoje.")
        return prazo

    def clean(self):
        dados = super().clean()
        setor = dados.get('setor')
        responsavel = dados.get('responsavel')
        servico = dados.get('servico')

        if setor and setor.empresa_id != self.usuario.empresa_id:
            self.add_error('setor', "Este setor não pertence à sua empresa.")

        if setor and responsavel and responsavel.setor_id != setor.id:
            self.add_error('responsavel', "Este funcionário não pertence ao setor escolhido.")

        if setor and servico:
            if servico.setor_id != setor.id:
                self.add_error('servico', "Este serviço não pertence ao setor escolhido.")

            elif servico.setor.empresa_id != self.usuario.empresa_id:
                self.add_error('servico', "Este serviço não pertence à sua empresa.")
                
        return dados


class StatusChamadoForm(forms.ModelForm):
    class Meta:
        model = Chamado
        fields = ["status"]

class AvaliacaoChamadoForm(forms.ModelForm):
    class Meta:
        model = Chamado
        fields = ["avaliacao", "comentario_avaliacao"]

        widgets = {
            "avaliacao": forms.RadioSelect(),
            "comentario_avaliacao": forms.Textarea(attrs={"rows": 3, "placeholder": "Deixe um comentário sobre o atendimento (opcional)..."}),
        }

        labels = {
            "avaliacao": "Como você avalia o atendimento?",
            "comentario_avaliacao": "Comentário",
        }

class MensagemForm(forms.ModelForm):
    class Meta:
        model = Mensagem
        fields = ["mensagem"]
        widgets = {"mensagem": forms.Textarea(attrs={"rows": 3, "placeholder": "Escreva uma atualização..."})}
        labels = {"mensagem": ""}

class AnexoForm(forms.ModelForm):
    class Meta:
        model = Anexo
        fields = ["arquivo"]

class ServicoForm(forms.ModelForm):
    class Meta:
        model = Servico
        fields = ['setor', 'nome']

    def __init__(self, empresa, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['setor'].queryset = Setor.objects.filter(
            empresa=empresa, ativo=True
        ).order_by('nome')