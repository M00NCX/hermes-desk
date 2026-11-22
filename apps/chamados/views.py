from django.http import FileResponse, Http404
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from .models import Anexo, Chamado, Historico
from .forms import ChamadoForm, StatusChamadoForm, AnexoForm, MensagemForm
from apps.contas.models import Usuario
from apps.notificacoes.models import Notificacao
from django.contrib import messages
import logging
import os

# Create your views here.

@login_required
def lista_chamados(request):
    if request.user.tipo == 'ADMIN':
        chamados = Chamado.objects.all()
    elif request.user.tipo == 'ATENDENTE':
        chamados = Chamado.objects.filter(setor=request.user.setor)
    else:
        chamados = Chamado.objects.filter(solicitante=request.user)
    return render(request, 'chamados/lista_chamados.html', {'chamados': chamados})

@login_required
def criar_chamado(request):
    #if request.user.empresa is None:
    #    messages.error(request, "Seu usuário não tem empresa. Não é possível abrir chamado.")
    #    return redirect('lista_chamados')

    if request.method == 'POST':
        form = ChamadoForm(request.POST)
        if form.is_valid():
            chamado = form.save(commit=False)
            chamado.solicitante = request.user
            chamado.empresa = request.user.empresa
            chamado.save()
            Historico.objects.create(
                chamado=chamado,
                usuario=request.user,
                descricao="Chamado aberto",
            )
            atendentes = Usuario.objects.filter(tipo="ATENDENTE", setor=chamado.setor)
            avisar(chamado, f"Novo chamado: {chamado.titulo}", atendentes)
            messages.success(request, "Chamado aberto.")
            return redirect('detalhes_chamado', chamado_id=chamado.id)
        else:
            messages.error(request, "Erro ao abrir chamado.")
    else:
        form = ChamadoForm()
    return render(request, 'chamados/form_chamado.html', {'form': form})

@login_required
def detalhes_chamado(request, chamado_id):
    chamado = get_object_or_404(Chamado, id=chamado_id)
    return render(request, 'chamados/detalhes_chamado.html', {
        'chamado': chamado,
        "form_status": StatusChamadoForm(instance=chamado),
        "historico": chamado.historico_set.all(),
        "mensagens": chamado.mensagem_set.all(),
        "anexos": chamado.anexo_set.all(),
        "form_mensagem": MensagemForm(),
        "form_anexo": AnexoForm(),
    })

@login_required
def atualizar_chamado(request, chamado_id):
    chamado = get_object_or_404(Chamado, id=chamado_id)
    if (request.user.tipo != "ADMIN" and (request.user != chamado.responsavel and chamado.responsavel)) or request.method != "POST":
        return redirect("detalhes_chamado", chamado_id=chamado.id)

    status_antes = chamado.get_status_display()
    responsavel_antes = chamado.responsavel if chamado.responsavel else None
    prioridade_antes = chamado.get_prioridade_display()

    form = StatusChamadoForm(request.POST, instance=chamado)
    if form.is_valid():
        form.save()
        partes = []
        if status_antes != chamado.get_status_display():
            partes.append(f"Status: {status_antes} → {chamado.get_status_display()}")
        if responsavel_antes != chamado.responsavel:
            partes.append(f"Responsável: {chamado.responsavel.nome}" if chamado.responsavel else "Responsável: Sem responsável")
        if prioridade_antes != chamado.get_prioridade_display():
            partes.append(f"Prioridade: {prioridade_antes} → {chamado.get_prioridade_display()}")
        if partes:
            Historico.objects.create(
                chamado=chamado,
                usuario=request.user,
                descricao="; ".join(partes),
            )
            avisar(
                chamado,
                f"Chamado atualizado: {chamado.titulo}",
                {chamado.solicitante, chamado.responsavel} - {request.user},
            )
    return redirect("detalhes_chamado", chamado_id=chamado.id)

@login_required
def criar_mensagem(request, chamado_id):
    chamado = get_object_or_404(Chamado, id=chamado_id)
    if chamado.status == 'ARQUIVADO':
        messages.error(request, "Chamado arquivado. Não é possível enviar mensagem.")
        return redirect('detalhes_chamado', chamado_id=chamado.id)
    if request.method == "POST":
        form = MensagemForm(request.POST)
        if form.is_valid():
            mensagem = form.save(commit=False)
            mensagem.chamado = chamado
            mensagem.autor = request.user
            mensagem.save()
            destinos = {chamado.solicitante, chamado.responsavel}
            destinos.update(chamado.em_copia.all())
            destinos.discard(request.user)
            avisar(chamado, f"Nova mensagem em {chamado.titulo}", destinos)
            Historico.objects.create(chamado=chamado,usuario=request.user,descricao=f"{chamado.responsavel.nome} enviou uma mensagem",)
            messages.success(request, "Mensagem enviada.")
        else:
            messages.error(request, "Escreva uma mensagem para enviar.")
    return redirect("detalhes_chamado", chamado_id=chamado.id)

@login_required
def criar_anexo(request, chamado_id):
    chamado = get_object_or_404(Chamado, id=chamado_id)
    if chamado.status == 'ARQUIVADO':
        messages.error(request, "Chamado arquivado. Não é possível enviar anexo.")
        return redirect('detalhes_chamado', chamado_id=chamado.id)
    if request.method == "POST":
        form = AnexoForm(request.POST, request.FILES)
        if form.is_valid():
            anexo = form.save(commit=False)
            anexo.chamado = chamado
            anexo.enviado_por = request.user
            anexo.save()
            Historico.objects.create(chamado=chamado,usuario=request.user,descricao=f"{chamado.responsavel.nome} anexou um arquivo",)
            messages.success(request, "Arquivo enviado.")
        else:
            messages.error(request, "Erro ao enviar arquivo.")
    return redirect("detalhes_chamado", chamado_id=chamado.id)
logger = logging.getLogger(__name__)

@login_required
def baixar_anexo(request, anexo_id):
    anexo = get_object_or_404(
        Anexo.objects.select_related('chamado'), id=anexo_id,
        chamado__in=Chamado(request.user),
    )
    try:
        arquivo = anexo.arquivo.open('rb')
    except FileNotFoundError:
        raise Http404('Arquivo não encontrado no armazenamento.')
    except Exception:
        logger.exception("Falha de download do anexo %s", anexo.id)
        raise Http404('Anexo indisponível.')
    return FileResponse(arquivo, as_attachment=True,
                        filename=os.path.basename(anexo.arquivo.name))

def avisar(chamado, texto, usuarios):
    for usuario in usuarios:
        if usuario is not None:
            Notificacao.objects.create(
                usuario=usuario,
                chamado=chamado,
                mensagem=texto,
            )