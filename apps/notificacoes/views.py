from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from .models import Notificacao
from django.core.paginator import Paginator
from django.views.decorators.cache import never_cache
# Create your views here.


@never_cache
@login_required
def lista_notificacoes(request):
    notas = request.user.notificacoes.select_related("chamado").order_by("-data")
    
    paginator = Paginator(notas, 5)
    pagina = request.GET.get("page")
    notas_pagina = paginator.get_page(pagina)

    return render(request, "notificacoes/lista.html", {"notas": notas_pagina})

# Abrir a notificação marca como lida e leva direto ao chamado
@never_cache
@login_required
def abrir_notificacao(request, notificacao_id):
    nota = get_object_or_404(Notificacao, id=notificacao_id, usuario=request.user)
    nota.lida = True
    nota.save()
    return redirect("detalhes_chamado", chamado_id=nota.chamado_id)

@never_cache
@login_required
def marcar_todas_lidas(request):
    if request.method == "POST":
        request.user.notificacoes.filter(lida=False).update(lida=True)
    return redirect("lista_notificacoes")

# Context processor (registrado no settings.py): deixa a quantidade de notificações
# não lidas disponível em todos os templates, para o contador do menu lateral
def notificacoes_nao_lidas(request):
    if request.user.is_authenticated:
        return {"notificacoes_nao_lidas": request.user.notificacoes.filter(lida=False).count()}
    return {}

@never_cache
@login_required
def marcar_como_lida(request, notificacao_id):
    if request.method == "POST":
        nota = get_object_or_404(
            Notificacao,
            id=notificacao_id,
            usuario=request.user
        )
        nota.lida = True
        nota.save(update_fields=["lida"])

    return redirect("lista_notificacoes")