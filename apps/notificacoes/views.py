from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from .models import Notificacao

# Create your views here.

@login_required
def lista_notificacoes(request):
    notas = request.user.notificacoes.all().order_by("-data")
    return render(request, "notificacoes/lista.html", {"notas": notas})

@login_required
def marcar_lida(request, notificacao_id):
    nota = get_object_or_404(Notificacao, id=notificacao_id, usuario=request.user)
    if request.method == "POST":
        nota.lida = True
        nota.save()
    return redirect("lista_notificacoes")