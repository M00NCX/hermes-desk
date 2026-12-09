from django.contrib import admin
from .models import Anexo, Chamado, Mensagem, Historico, Servico

#Inlines
class MensagemInline(admin.TabularInline):
    model = Mensagem
    fk_name = "chamado"
    extra = 0

class AnexoInline(admin.TabularInline):
    model = Anexo
    fk_name = "chamado"
    extra = 0

class HistoricoInline(admin.TabularInline):
    model = Historico
    fk_name = "chamado"
    extra = 0

# Configuração do Admin para o chamado
class ChamadoAdmin(admin.ModelAdmin):
    inlines = [MensagemInline, AnexoInline, HistoricoInline]
    list_display = ('numero', 'titulo', 'empresa', 'setor', 'responsavel', 'servico', 'tipo', 'status', 'prioridade', 'prazo')
    search_fields = ('titulo', 'descricao', 'empresa__nome', 'responsavel__nome', 'solicitante__nome')
    list_filter = ('status', 'setor', 'prioridade', 'tipo', 'empresa')

# Criação de tipo de serviço para o admin
class ServicoAdmin(admin.ModelAdmin):
    list_display = ("nome", "setor")
    search_fields = ("nome", "setor__nome")

admin.site.register(Chamado, ChamadoAdmin)
admin.site.register(Servico, ServicoAdmin)
