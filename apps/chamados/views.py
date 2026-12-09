from django.http import FileResponse, Http404
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.urls import reverse
from django.utils import timezone
from .models import Anexo, Chamado, Historico, chamados_do_usuario, Servico
from .forms import ChamadoForm, StatusChamadoForm, AnexoForm, MensagemForm, ServicoForm, AvaliacaoChamadoForm
from apps.notificacoes.models import Notificacao
from django.contrib import messages
from django.db.models import ProtectedError
from django.core.paginator import Paginator
import logging
import os
from django.views.decorators.cache import never_cache

logger = logging.getLogger(__name__)

# Create your views here.
@never_cache
@login_required
def lista_chamados(request):
    chamados = chamados_do_usuario(request.user).select_related("responsavel", "solicitante")

    # Filtros simples pela URL: ?caixa=recebidos|enviados e ?status=ABERTO...
    caixa = request.GET.get("caixa", "")
    if caixa == "recebidos":
        chamados = chamados.filter(responsavel=request.user)
    elif caixa == "enviados":
        chamados = chamados.filter(solicitante=request.user)

    status = request.GET.get("status", "")
    if status:
        chamados = chamados.filter(status=status)

    # adição da paginação (deixei 5 por página, depois ajustar)
    paginator = Paginator(chamados, 5)
    pagina = request.GET.get("page")
    chamados_pagina = paginator.get_page(pagina)

    return render(request, 'chamados/lista_chamados.html', {
        'chamados': chamados_pagina,
        'caixa': caixa,
        'status': status,
        'status_choices': Chamado.Status.choices,
        'hoje': timezone.localdate(),
    })
@never_cache
@login_required
def criar_chamado(request):
    if request.user.empresa is None:
        messages.error(request, "Seu usuário não tem empresa. Não é possível abrir chamado.")
        return redirect('lista_chamados')

    if request.method == 'POST':
        form = ChamadoForm(request.user, request.POST, request.FILES)
        if form.is_valid():
            chamado = form.save(commit=False)
            chamado.solicitante = request.user
            chamado.empresa = request.user.empresa
            chamado.save()
            for arquivo in form.cleaned_data['anexos']:
                Anexo.objects.create(chamado=chamado, arquivo=arquivo, enviado_por=request.user)
            registrar(chamado, request.user, "Chamado enviado (aguardando aceitação)")
            avisar(chamado, f"Você recebeu um novo chamado: {chamado.titulo}", [chamado.responsavel])
            enviar_email_novo_chamado(request, chamado)
            messages.success(request, f"Chamado #{chamado.numero} enviado. Aguardando aceite.")
            return redirect('detalhes_chamado', chamado_id=chamado.id)
        messages.error(request, "Verifique os campos do formulário.")
    else:
        form = ChamadoForm(request.user)
    return render(request, 'chamados/form_chamado.html', {
        'form': form,
        'dados_destino': form.dados_destino(),
    })


# Adicionei uma função para aceitar o chamado, evitando que ele já seja criado como novo e já aberto

@never_cache
@login_required
def aceitar_chamado(request, chamado_id):
    chamado = get_object_or_404(chamados_do_usuario(request.user), id=chamado_id)

    # só o responsável e só se ainda estiver Novo
    if request.user != chamado.responsavel or request.method != "POST":
        return redirect("detalhes_chamado", chamado_id=chamado.id)

    if chamado.status != Chamado.Status.NOVO:
        messages.error(request, "Este chamado já foi aceito.")
        return redirect("detalhes_chamado", chamado_id=chamado.id)

    chamado.status = Chamado.Status.ABERTO
    chamado.save()

    registrar(chamado, request.user, "Chamado aceito")
    avisar(
        chamado,
        f"O chamado \"{chamado.titulo}\" foi aceito.",
        [chamado.solicitante],
    )
    messages.success(request, "Chamado aceito.")
    return redirect("detalhes_chamado", chamado_id=chamado.id)


@never_cache
@login_required
def detalhes_chamado(request, chamado_id):
    chamado = get_object_or_404(chamados_do_usuario(request.user), id=chamado_id)
    return render(request, 'chamados/detalhes_chamado.html', {
        'chamado': chamado,
        'pode_aceitar': (request.user == chamado.responsavel and chamado.status == Chamado.Status.NOVO),
        'pode_atualizar': ( request.user == chamado.responsavel and chamado.status != Chamado.Status.NOVO),
        "pode_avaliar": (request.user == chamado.solicitante and chamado.status == Chamado.Status.FECHADO and chamado.avaliacao is None),
        "form_status": StatusChamadoForm(instance=chamado),
        "form_avaliacao": AvaliacaoChamadoForm(instance=chamado),
        "historico": chamado.historico_set.select_related("usuario"),
        "mensagens": chamado.mensagem_set.select_related("autor"),
        "anexos": chamado.anexo_set.select_related("enviado_por"),
        "form_mensagem": MensagemForm(),
        "form_anexo": AnexoForm(),
    })

# Só o funcionário que recebeu o chamado atualiza o status
@never_cache
@login_required
def atualizar_chamado(request, chamado_id):
    chamado = get_object_or_404(chamados_do_usuario(request.user), id=chamado_id)
    if request.user != chamado.responsavel or request.method != "POST":
        return redirect("detalhes_chamado", chamado_id=chamado.id)

    status_antes = chamado.get_status_display()

    form = StatusChamadoForm(request.POST, instance=chamado)
    if form.is_valid() and form.has_changed():
        
        if chamado.status == Chamado.Status.FECHADO:
            chamado.data_fechamento = timezone.now()
        elif status_antes == Chamado.Status.FECHADO:
            chamado.data_fechamento = None
        form.save()

        registrar(chamado, request.user, f"Status: {status_antes} → {chamado.get_status_display()}")
        avisar(chamado, f"Status do chamado \"{chamado.titulo}\": {chamado.get_status_display()}", [chamado.solicitante])
        messages.success(request, "Status atualizado.")
    return redirect("detalhes_chamado", chamado_id=chamado.id)

@never_cache
@login_required
def criar_mensagem(request, chamado_id):
    chamado = get_object_or_404(chamados_do_usuario(request.user), id=chamado_id)
    if chamado.status == Chamado.Status.ARQUIVADO:
        messages.error(request, "Chamado arquivado. Não é possível enviar mensagem.")
        return redirect('detalhes_chamado', chamado_id=chamado.id)
    if request.method == "POST":
        form = MensagemForm(request.POST)
        if form.is_valid():
            mensagem = form.save(commit=False)
            mensagem.chamado = chamado
            mensagem.autor = request.user
            mensagem.save()
            avisar(chamado, f"Nova mensagem em {chamado.titulo}", participantes(chamado, request.user))
            messages.success(request, "Mensagem enviada.")
        else:
            messages.error(request, "Escreva uma mensagem para enviar.")
    return redirect("detalhes_chamado", chamado_id=chamado.id)

@never_cache
@login_required
def criar_anexo(request, chamado_id):
    chamado = get_object_or_404(chamados_do_usuario(request.user), id=chamado_id)
    if chamado.status == Chamado.Status.ARQUIVADO:
        messages.error(request, "Chamado arquivado. Não é possível enviar anexo.")
        return redirect('detalhes_chamado', chamado_id=chamado.id)
    if request.method == "POST":
        form = AnexoForm(request.POST, request.FILES)
        if form.is_valid():
            anexo = form.save(commit=False)
            anexo.chamado = chamado
            anexo.enviado_por = request.user
            anexo.save()
            registrar(chamado, request.user, f"Anexou o arquivo {anexo.nome_arquivo}")
            avisar(chamado, f"Novo anexo em {chamado.titulo}", participantes(chamado, request.user))
            messages.success(request, "Arquivo enviado.")
        else:
            messages.error(request, "Erro ao enviar arquivo.")
    return redirect("detalhes_chamado", chamado_id=chamado.id)

@never_cache
@login_required
def baixar_anexo(request, anexo_id):
    # O anexo só é baixado por quem pode ver o chamado dele
    anexo = get_object_or_404(Anexo, id=anexo_id, chamado__in=chamados_do_usuario(request.user))
    try:
        arquivo = anexo.arquivo.open('rb')
    except FileNotFoundError:
        raise Http404('Arquivo não encontrado no armazenamento.')
    except Exception:
        logger.exception("Falha de download do anexo %s", anexo.id)
        raise Http404('Anexo indisponível.')
    return FileResponse(arquivo, as_attachment=True,
                        filename=os.path.basename(anexo.arquivo.name))

@never_cache
@login_required
def avaliar_chamado(request, chamado_id):
    chamado = get_object_or_404(Chamado, id=chamado_id, solicitante=request.user,)

    # Só chamados fechados podem ser avaliados
    if chamado.status != Chamado.Status.FECHADO:
        messages.error(request, "Só é possível avaliar chamados concluídos.")
        return redirect("detalhes_chamado", chamado_id=chamado.id)

    # Impede avaliações duplicadas
    if chamado.avaliacao is not None:
        messages.error(request, "Este chamado já foi avaliado.")
        return redirect("detalhes_chamado", chamado_id=chamado.id)

    if request.method == "POST":
        form = AvaliacaoChamadoForm(request.POST, instance=chamado)

        if form.is_valid():
            chamado = form.save(commit=False)
            chamado.save(update_fields=["avaliacao","comentario_avaliacao",])

            registrar(chamado, request.user, f"Chamado avaliado com nota {chamado.avaliacao}/5",)

            avisar(chamado,f"O chamado #{chamado.numero} recebeu uma avaliação.",[chamado.responsavel],)

            messages.success(request, "Sua avaliação foi registrada com sucesso!")
            return redirect("detalhes_chamado", chamado_id=chamado.id)

    else:
        form = AvaliacaoChamadoForm(instance=chamado)

    return redirect("detalhes_chamado", chamado_id=chamado.id)

# ---------- Funções auxiliares ----------

def registrar(chamado, usuario, descricao):
    Historico.objects.create(chamado=chamado, usuario=usuario, descricao=descricao)

# Quem participa da conversa (solicitante e funcionário), menos quem fez a ação
def participantes(chamado, autor):
    return {chamado.solicitante, chamado.responsavel} - {autor}

def avisar(chamado, texto, usuarios):
    for usuario in usuarios:
        if usuario is not None:
            Notificacao.objects.create(
                usuario=usuario,
                chamado=chamado,
                mensagem=texto,
            )

def enviar_email_novo_chamado(request, chamado):
    link = request.build_absolute_uri(reverse("detalhes_chamado", args=[chamado.id]))
    send_mail(
        subject=f"Hermes Desk - Novo chamado #{chamado.numero}",
        message=(
            f"Olá, {chamado.responsavel.nome}!\n\n"
            f"{chamado.solicitante.nome} abriu um chamado para você:\n"
            f"{chamado.titulo} ({chamado.servico.nome} · prioridade {chamado.get_prioridade_display()})\n"
            f"Prazo: {chamado.prazo:%d/%m/%Y}\n\n"
            f"Acesse: {link}\n"
        ),
        from_email=None,
        recipient_list=[chamado.responsavel.email],
        fail_silently=True,
    )

@never_cache
@login_required
def lista_servicos(request):

    if not request.user.is_empresa:
        return redirect('inicio')

    servicos = Servico.objects.filter(setor__empresa=request.user.empresa).select_related('setor').order_by('setor__nome', 'nome')

    paginator = Paginator(servicos, 5)
    pagina = request.GET.get("page")
    servicos_pagina = paginator.get_page(pagina)


    return render(request,'chamados/lista_servicos.html',{'servicos': servicos_pagina})

@never_cache
@login_required
def criar_servico(request):

    if not request.user.is_empresa:
        return redirect('inicio')

    if request.method == 'POST':
        form = ServicoForm(request.user.empresa,request.POST)

        if form.is_valid():
            servico = form.save(commit=False)
            servico.save()
            messages.success(request, 'Serviço cadastrado com sucesso!')
            return redirect('lista_servicos')
        
    else:
        form = ServicoForm(request.user.empresa)

    return render(request,'chamados/form_servico.html',{'form': form})

@never_cache
@login_required
def editar_servico(request, pk):

    if not request.user.is_empresa:
        return redirect('inicio')

    servico = get_object_or_404(Servico,pk=pk,setor__empresa=request.user.empresa)

    if request.method == 'POST':
        form = ServicoForm(request.user.empresa, request.POST, instance=servico)

        if form.is_valid():
            form.save()
            messages.success(request, 'Serviço atualizado com sucesso!')
            return redirect('lista_servicos')
    else:
        form = ServicoForm(request.user.empresa,instance=servico)

    return render(request, 'chamados/form_servico.html', {'form': form})


# teste para não excluir serviço se houver chamados vinculados a ele (o que o trecho acima deixava fazer)
# @login_required
# def excluir_servico(request, pk):

#     if not request.user.is_empresa:
#         return redirect('inicio')

#     servico = get_object_or_404(Servico,pk=pk,setor__empresa=request.user.empresa)

#     if request.method == 'POST':
#         servico.delete()
#         messages.success(request, 'Serviço excluído com sucesso!')
#         return redirect('lista_servicos')

#     return render(request, 'chamados/lista_servicos.html', {'servico': servico})

@never_cache
@login_required
def excluir_servico(request, pk):
    if not request.user.is_empresa:
        return redirect('inicio')

    servico = get_object_or_404(Servico, pk=pk, setor__empresa=request.user.empresa)

    if request.method == 'POST':
        try:
            servico.delete()
            messages.success(request, 'Serviço excluído com sucesso!')
        except ProtectedError:
            messages.error(
                request,
                'Não é possível excluir este serviço porque existem chamados vinculados a ele.'
            )
        return redirect('lista_servicos')

    return redirect('lista_servicos')