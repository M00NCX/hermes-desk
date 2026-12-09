from django.db import models
from django.db.models import Max, Q
from apps.contas.models import Empresa, Usuario, Setor

# Create your models here.

# Modelo de serviço de um determinado setor
class Servico(models.Model):
    setor = models.ForeignKey(Setor, on_delete=models.CASCADE, related_name="servicos")
    nome = models.CharField(max_length=100)

    class Meta:
        ordering = ["nome"]
        unique_together = ["setor", "nome"]

    def __str__(self):
        return f"{self.nome} - {self.setor.nome}"


# Modelo do chamado
class Chamado(models.Model):
    class Tipo(models.TextChoices):
        SOLICITACAO = "SOLICITACAO", "Solicitação"
        DUVIDA = "DUVIDA", "Dúvida"
        ACESSO = "ACESSO", "Acesso"
        MELHORIA = "MELHORIA", "Melhoria"
        PROBLEMA = "PROBLEMA", "Problema"
        OUTRO = "OUTRO", "Outro"

    class Status(models.TextChoices):
        NOVO = "NOVO", "Novo"
        ABERTO = "ABERTO", "Aberto"
        EM_ANDAMENTO = "EM_ANDAMENTO", "Em andamento"
        FECHADO = "FECHADO", "Concluído"
        ARQUIVADO = "ARQUIVADO", "Arquivado"

    class Prioridade(models.TextChoices):
        BAIXA = "BAIXA", "Baixa"
        MEDIA = "MEDIA", "Média"
        ALTA = "ALTA", "Alta"

    class Avaliacao(models.IntegerChoices):
        PÉSSIMO = 1, "1 estrela"
        RUIM = 2, "2 estrelas"
        MÉDIO = 3, "3 estrelas"
        BOM = 4, "4 estrelas"
        ÓTIMO = 5, "5 estrelas"

    setor = models.ForeignKey(Setor, on_delete=models.PROTECT, related_name="chamados")
    responsavel = models.ForeignKey(Usuario, on_delete=models.PROTECT, related_name="chamados_recebidos", null=True, verbose_name="funcionário")
    servico = models.ForeignKey(Servico, on_delete=models.PROTECT, related_name="chamados", verbose_name="tipo de serviço")

    titulo = models.CharField("título", max_length=100)
    tipo = models.CharField(max_length=20, choices=Tipo.choices)
    prioridade = models.CharField(max_length=20, choices=Prioridade.choices)
    descricao = models.TextField("detalhes")
    prazo = models.DateField()

    status = models.CharField(max_length=20, choices=Status.choices, default=Status.NOVO)
    empresa = models.ForeignKey(Empresa, on_delete=models.PROTECT, related_name="chamados")
    solicitante = models.ForeignKey(Usuario, on_delete=models.PROTECT, related_name="solicitacoes")
    data_abertura = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)
    data_fechamento = models.DateTimeField(null=True, blank=True, verbose_name="data de fechamento")
    
    avaliacao = models.PositiveSmallIntegerField(choices=Avaliacao.choices, null=True, blank=True)
    comentario_avaliacao = models.TextField("comentário da avaliação", blank=True,)

    numero = models.PositiveIntegerField(editable=False, null=True)

    class Meta:
        ordering = ["-data_abertura"]
        unique_together = ["empresa", "numero"]

    def save(self, *args, **kwargs):
        if self.numero is None and self.empresa_id:
            ultimo = (
                Chamado.objects.filter(empresa_id=self.empresa_id)
                .aggregate(Max("numero"))["numero__max"]
                or 0
            )
            self.numero = ultimo + 1
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Chamado #{self.numero} - {self.titulo}"

    @property
    def encerrado(self):
        return self.status in (self.Status.FECHADO, self.Status.ARQUIVADO)


# A empresa vê tudo e o funcionário vê apenas os chamados que ele é responsável ou abriu
def chamados_do_usuario(usuario):
    if usuario.tipo == Usuario.Tipo.ADMIN:
        return Chamado.objects.all()
    if usuario.is_empresa:
        return Chamado.objects.filter(empresa=usuario.empresa)
    return Chamado.objects.filter(Q(solicitante=usuario) | Q(responsavel=usuario))


class Mensagem(models.Model):
    chamado = models.ForeignKey(Chamado, on_delete=models.CASCADE)
    autor = models.ForeignKey(Usuario, on_delete=models.PROTECT)
    mensagem = models.TextField()
    data_horario = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["data_horario"]

    def __str__(self):
        return f"Mensagem {self.id} - {self.autor.nome} - {self.data_horario}"

class Anexo(models.Model):
    chamado = models.ForeignKey(Chamado, on_delete=models.CASCADE)
    arquivo = models.FileField(upload_to="anexos/")
    enviado_por = models.ForeignKey(Usuario, on_delete=models.PROTECT)
    data_envio = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Anexo {self.id} - {self.arquivo.name}"

    @property
    def nome_arquivo(self):
        return self.arquivo.name.split("/")[-1]

class Historico(models.Model):
    chamado = models.ForeignKey(Chamado, on_delete=models.CASCADE)
    usuario = models.ForeignKey(Usuario, on_delete=models.PROTECT)
    descricao = models.TextField()
    data = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-data"]
    
    def __str__(self):
        return f"Atualização do chamado #{self.chamado.numero}"
