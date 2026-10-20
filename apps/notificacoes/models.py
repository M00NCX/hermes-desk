from django.db import models
from apps.chamados.models import Chamado
from apps.contas.models import Usuario

# Create your models here.

class Notificacao(models.Model):
    usuario = models.ForeignKey(Usuario, on_delete=models.CASCADE, related_name="notificacoes")
    chamado = models.ForeignKey(Chamado, on_delete=models.CASCADE)
    mensagem = models.TextField()
    lida = models.BooleanField(default=False)
    data = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Nova notificação para {self.usuario.nome}"
        