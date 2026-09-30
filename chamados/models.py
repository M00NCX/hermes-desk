from django.db import models
from contas.models import Empresa, Usuario

# Create your models here.

# Modelo do chamado
class Chamado(models.Model):
    titulo = models.CharField(max_length=100)
    descricao = models.TextField()
    tipo = models.CharField(max_length=100,
        choices=[ ("FUNCIONALIDADE", "Funcionalidade"),
        ("PROBLEMA", "Problema"),
        ("BUG", "Bug"),
        ("MELHORIA", "Melhoria"),
        ("CADASTRO", "Cadastro"),
        #analisar se separa tipo de chamado do setor, ou se deixa tudo junto. Por enquanto deixei tudo junto.
        ("COMPRAS", "Compras"),
        ("RH", "RH"),
        ("SERVIÇOS GERAIS", "Serviços Gerais"),
        ("TI", "TI"),
        ("OUTRO", "Outro")
    ])
    status = models.CharField(max_length=20,
        choices=[
        ("ABERTO", "Aberto"),
        ("EM_ANDAMENTO", "Em Andamento"),
        ("FECHADO", "Fechado"),
    ], default="ABERTO")
    class prioridade(models.TextChoices):
        BAIXA = "BAIXA", "Baixa"
        MEDIA = "MEDIA", "Média"
        ALTA = "ALTA", "Alta"
    prioridade = models.CharField(max_length=20, choices=prioridade.choices, default=prioridade.MEDIA)        
    prazo = models.DateField()
    empresa = models.ForeignKey(Empresa, on_delete=models.PROTECT)
    #acho que a gente pode colocar um usuário em cópia, se acharem melhor sem, podem tirar
    em_copia = models.ManyToManyField(Usuario, related_name="chamados_em_copia", blank=True)
    solicitante = models.ForeignKey(Usuario, on_delete=models.PROTECT, related_name="solicitacoes")
    responsavel = models.ForeignKey(Usuario, on_delete=models.PROTECT, related_name="chamados_responsavel", null=True, blank=True)
    data_abertura = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Chamado {self.id} - {self.titulo}"

 # obs: coloquei só algumas categorias de chamados, mas podem adicionar mais.
 # o mesmo vale para status

class Mensagem(models.Model):
    chamado = models.ForeignKey(Chamado, on_delete=models.CASCADE)
    autor = models.ForeignKey(Usuario, on_delete=models.PROTECT)
    mensagem = models.TextField()
    data_horario = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Mensagem {self.id} - {self.autor.nome} - {self.data_horario}"

class Anexo(models.Model):
    chamado = models.ForeignKey(Chamado, on_delete=models.CASCADE)
    arquivo = models.FileField(upload_to="anexos/")
    enviado_por = models.ForeignKey(Usuario, on_delete=models.PROTECT)
    data_envio = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Anexo {self.id} - {self.arquivo.name}"

class Historico(models.Model):
    chamado = models.ForeignKey(Chamado, on_delete=models.CASCADE)
    usuario = models.ForeignKey(Usuario, on_delete=models.PROTECT)
    descricao = models.TextField()
    data = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Atualização do chamado {self.chamado.id}"
    
#aqui em histórico não precisa de mais atributos, fiquei em dúvida
