from django.contrib import admin
from .models import Anexo, Chamado, Mensagem, Historico

#Inlines
class MensagemInline(admin.TabularInline):
    model = Mensagem
    fk_name = "chamado"
    extra = 1

class AnexoInline(admin.TabularInline):
    model = Anexo
    fk_name = "chamado"
    extra = 1

class HistoricoInline(admin.TabularInline):
    model = Historico
    fk_name = "chamado"
    extra = 1

# Configuração do Admin para o chamado
class ChamadoAdmin(admin.ModelAdmin):
    inlines = [MensagemInline, AnexoInline, HistoricoInline]
    list_display = ('titulo', 'descricao', 'setor', 'tipo', 'status', 'prioridade')
    search_fields = ('setor', 'tipo', 'prioridade', 'data_abertura')
    list_filter = ('status', 'setor', 'prioridade', 'tipo')

#Registros
admin.site.register(Chamado, ChamadoAdmin)