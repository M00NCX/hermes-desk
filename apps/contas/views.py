from django.contrib.auth import login, logout, views as auth_views
from django.contrib.auth.tokens import default_token_generator
from django.shortcuts import redirect, render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.contrib import messages
from django.utils.http import url_has_allowed_host_and_scheme, urlsafe_base64_decode
from .models import Usuario, Setor
from .forms import LoginForm, FuncionarioForm, EditarFuncionarioForm, FinalizarContaForm, SetorForm, PerfilForm
from .emails import enviar_convite
from apps.chamados.models import Chamado, chamados_do_usuario
from django.db.models import ProtectedError
from django.core.paginator import Paginator
from django.views.decorators.cache import never_cache
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import update_session_auth_hash
from django.db.models import Count, Avg, Q

# Create your views here.

@never_cache
def login_view(request):
    if request.method == "POST":
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            usuario = form.get_user()
            login(request, usuario)
            # Nós (administradores do sistema) usamos o Django Admin
            if usuario.tipo == Usuario.Tipo.ADMIN:
                return redirect("admin:index")
            proxima = request.GET.get("next")
            if proxima and url_has_allowed_host_and_scheme(proxima, allowed_hosts={request.get_host()}):
                return redirect(proxima)
            return redirect("inicio")
    else:
        form = LoginForm(request)
    return render(request, "contas/login.html", {"form": form})

def logout_view(request):
    if request.method == "POST":
        logout(request)
        messages.success(request, "Logout realizado.")
    return redirect("login")


# Toda a presepada pra redefinir a senha fica nesses 4 defs

def redefinir_senha(request):

    redefinicao = auth_views.PasswordResetView.as_view(
        template_name='contas/redefinicao-de-senha/redefinir_senha.html',
        email_template_name='contas/redefinicao-de-senha/email_redefinicao.txt',
        subject_template_name='contas/redefinicao-de-senha/email_redefinicao_assunto.txt',
        success_url='/redefinir-senha/enviada/'
    )

    return redefinicao(request)


def redefinir_senha_enviada(request):

    enviado = auth_views.PasswordResetDoneView.as_view(
        template_name='contas/redefinicao-de-senha/resultado.html',
        extra_context={
            'titulo': 'Verifique seu e-mail',
            'mensagem': (
                'Se existir uma conta associada ao endereço informado, '
                'você receberá um e-mail com as instruções para redefinir sua senha.'
            )
        }
    )

    return enviado(request)


def nova_senha(request, uidb64, token):

    nova_senha = auth_views.PasswordResetConfirmView.as_view(
        template_name='contas/redefinicao-de-senha/nova_senha.html',
        success_url='/redefinir-senha/sucesso/'
    )

# ATENÇÃO: O bendito terminal quebra o token! Copie o link inteiro até a última barra e apague o espaço e o = que ficará entre as duas partes dele.
    return nova_senha(request, uidb64=uidb64, token=token) 


def senha_redefinida(request):

    redefinida = auth_views.PasswordResetCompleteView.as_view(
        template_name='contas/redefinicao-de-senha/resultado.html',
        extra_context={
            'titulo': 'Senha redefinida!',
            'mensagem': (
                'Sua senha foi alterada com sucesso. '
                'Agora você já pode acessar sua conta.'
            )
        }
    )

    return redefinida(request)

@never_cache    
@login_required
def inicio_view(request):
    chamados = chamados_do_usuario(request.user)
    resumo = {
        "abertos": chamados.filter(status="ABERTO").count(),
        "em_andamento": chamados.filter(status="EM_ANDAMENTO").count(),
        "fechados": chamados.filter(status="FECHADO").count(),
        "arquivados": chamados.filter(status="ARQUIVADO").count(),
        "recebidos": chamados.filter(responsavel=request.user).exclude(status__in=["FECHADO", "ARQUIVADO"]).count(),
    }
    tem_notificacoes_nao_lidas = request.user.notificacoes.filter(
        lida=False
    ).exists()

    contexto = {"resumo": resumo, "tem_notificacoes_nao_lidas": tem_notificacoes_nao_lidas}

    # Estatisticas da empresa
    if request.user.is_empresa and request.user.empresa:

        contexto["estatisticas"] = estatisticas_empresa(request.user.empresa)

    # Estatisticas do funcionário
    elif request.user.is_funcionario:

        contexto["estatisticas"] = estatisticas_funcionario(request.user)

    return render(request, "contas/inicio.html", contexto)

# Link enviado por e-mail para a empresa ou o funcionário definir a senha
def finalizar_conta(request, uidb64, token):
    try:
        usuario = Usuario.objects.get(pk=urlsafe_base64_decode(uidb64).decode())
    except (TypeError, ValueError, OverflowError, Usuario.DoesNotExist):
        usuario = None

    if usuario is None or not default_token_generator.check_token(usuario, token):
        messages.error(request, "Link inválido ou expirado. Peça um novo convite.")
        return redirect("login")

    if request.method == "POST":
        form = FinalizarContaForm(usuario, request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Conta finalizada! Agora é só entrar com seu e-mail e senha.")
            return redirect("login")
    else:
        form = FinalizarContaForm(usuario)
    return render(request, "contas/finalizar_conta.html", {"form": form, "usuario": usuario})


# Área de gerenciamento da empresa

def checar_empresa(usuario):
    if not usuario.is_empresa:
        raise PermissionDenied

@never_cache
@login_required
def lista_funcionarios(request):
    checar_empresa(request.user)
    funcionarios = Usuario.objects.filter(empresa=request.user.empresa, tipo=Usuario.Tipo.FUNCIONARIO).order_by("setor", "nome")

    paginator = Paginator(funcionarios, 10)
    pagina = request.GET.get("page")
    funcionarios_pagina = paginator.get_page(pagina)

    return render(request, "contas/lista_funcionarios.html", {"funcionarios": funcionarios_pagina})

@never_cache
@login_required
def criar_funcionario(request):
    checar_empresa(request.user)
    if request.method == "POST":
        form = FuncionarioForm(request.user.empresa, request.POST)
        if form.is_valid():
            funcionario = form.save(commit=False)
            funcionario.tipo = Usuario.Tipo.FUNCIONARIO
            funcionario.empresa = request.user.empresa
            funcionario.set_unusable_password()
            funcionario.save()
            enviar_convite(request, funcionario)
            messages.success(request, f"Funcionário cadastrado. Convite enviado para {funcionario.email}.")
            return redirect("lista_funcionarios")
    else:
        form = FuncionarioForm(request.user.empresa)
    return render(request, "contas/form_funcionario.html", {"form": form, "titulo": "Novo funcionário"})

@never_cache
@login_required
def editar_funcionario(request, usuario_id):
    checar_empresa(request.user)
    funcionario = get_object_or_404(
        Usuario, id=usuario_id, empresa=request.user.empresa, tipo=Usuario.Tipo.FUNCIONARIO
    )
    if request.method == "POST":
        form = EditarFuncionarioForm(request.user.empresa, request.POST, instance=funcionario)
        if form.is_valid():
            form.save()
            messages.success(request, "Funcionário atualizado.")
            return redirect("lista_funcionarios")
    else:
        form = EditarFuncionarioForm(request.user.empresa, instance=funcionario)
    return render(request, "contas/form_funcionario.html", {"form": form, "titulo": f"Editar {funcionario.nome}"})

@never_cache
@login_required
def reenviar_convite(request, usuario_id):
    checar_empresa(request.user)
    funcionario = get_object_or_404(
        Usuario, id=usuario_id, empresa=request.user.empresa, tipo=Usuario.Tipo.FUNCIONARIO
    )
    if request.method == "POST" and not funcionario.conta_finalizada:
        enviar_convite(request, funcionario)
        messages.success(request, f"Convite reenviado para {funcionario.email}.")
    return redirect("lista_funcionarios")


@never_cache
@login_required
def lista_setores(request):

    if not request.user.is_empresa:
        return redirect('inicio')

    setores = Setor.objects.filter(empresa=request.user.empresa).order_by('nome')

    paginator = Paginator(setores, 10)
    pagina = request.GET.get("page")
    setores_pagina = paginator.get_page(pagina)

    return render(request, 'contas/lista_setores.html',{'setores': setores_pagina})


@never_cache
@login_required
def criar_setor(request):

    if not request.user.is_empresa:
        return redirect('inicio')

    if request.method == 'POST':
        form = SetorForm(request.POST)
        if form.is_valid():
            setor = form.save(commit=False)
            setor.empresa = request.user.empresa
            setor.save()

            messages.success(request, 'Setor cadastrado com sucesso!')
            return redirect('lista_setores')
    else:
        form = SetorForm()

    return render(request,'contas/form_setores.html',{'form': form})

@never_cache
@login_required
def editar_setor(request, pk):

    if not request.user.is_empresa:
        return redirect('inicio')

    setor = get_object_or_404(Setor,pk=pk,empresa=request.user.empresa)
    if request.method == 'POST':
        form = SetorForm(request.POST, instance=setor)

        if form.is_valid():
            form.save()
            messages.success(request, 'Setor atualizado com sucesso!')
            return redirect('lista_setores')
    else:
        form = SetorForm(instance=setor)

    return render(request, 'contas/form_setores.html', {'form': form})


# @login_required
# def excluir_setor(request, pk):

#     if not request.user.is_empresa:
#         return redirect('inicio')
        
#     setor = get_object_or_404(Setor,pk=pk,empresa=request.user.empresa)

#     if request.method == 'POST':
#         setor.delete()
#         messages.success(request, 'Setor excluído com sucesso!')
#         return redirect('lista_setores')

#     return render(request, 'contas/lista_setores', {'setor': setor})


# teste para não excluir setor se houver funcionários ou chamados vinculados a ele (o que o trecho acima deixava fazer)
@never_cache
@login_required
def excluir_setor(request, pk):

    if not request.user.is_empresa:
        return redirect('inicio')

    setor = get_object_or_404(Setor, pk=pk, empresa=request.user.empresa)

    if request.method == 'POST':
        try:
            setor.delete()
            messages.success(request, 'Setor excluído com sucesso!')
        except ProtectedError:
            messages.error(
                request,
                'Não é possível excluir este setor porque existem funcionários ou chamados vinculados a ele.'
            )
        return redirect('lista_setores')
    return redirect('lista_setores')


# área para o usuário editar seu perfil - telefone nome e senha (o email está dando problema, não pode ser editado)
@never_cache
@login_required
def perfil_usuario(request):

    editando =  request.method == 'POST' or request.GET.get('editar') == '1'

    if request.method == 'POST':
        form = PerfilForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Perfil atualizado com sucesso!')
            return redirect('perfil_usuario')
    else:
        form = PerfilForm(instance=request.user) if editando else None

    return render(request, 'contas/perfil_usuario.html', {'form': form, 'editando': editando})

@never_cache
@login_required
def alterar_senha(request):
    
    if request.method == "POST":
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            form.save()
            update_session_auth_hash(request, form.user)  # não desloga
            messages.success(request, "Senha alterada com sucesso!")
            return redirect("perfil_usuario")
    else:
        form = PasswordChangeForm(request.user)
    return render(request, "contas/alterar_senha.html", {"form": form})

# Aqui eu tô fazendo as estatisticas úteis para colocar na tela inicial

def estatisticas_empresa(empresa):

    setores = Setor.objects.filter(empresa=empresa).annotate(

        novos = Count("chamados", filter = Q(chamados__status=Chamado.Status.NOVO), distinct=True),
        abertos = Count("chamados", filter = Q(chamados__status=Chamado.Status.ABERTO), distinct=True),
        andamento = Count("chamados", filter = Q(chamados__status=Chamado.Status.EM_ANDAMENTO), distinct=True),
        fechados = Count("chamados", filter = Q(chamados__status=Chamado.Status.FECHADO), distinct=True),
        arquivados = Count("chamados", filter = Q(chamados__status=Chamado.Status.ARQUIVADO), distinct=True),

        media_avaliacao = Avg("chamados__avaliacao"),
        total_avaliacoes = Count("chamados", filter = Q(chamados__avaliacao__isnull=False), distinct=True),

        nota_1 = Count("chamados", filter = Q(chamados__avaliacao = 1), distinct=True),
        nota_2 = Count("chamados", filter = Q(chamados__avaliacao = 2), distinct=True),
        nota_3 = Count("chamados", filter = Q(chamados__avaliacao = 3), distinct=True),
        nota_4 = Count("chamados", filter = Q(chamados__avaliacao = 4), distinct=True),
        nota_5 = Count("chamados", filter = Q(chamados__avaliacao = 5), distinct=True),

    ).order_by("nome")

    dados_setores = []

    for setor in setores:
        dados_setores.append({
            "nome": setor.nome,
            "novos": setor.novos,
            "abertos": setor.abertos,
            "andamento": setor.andamento,
            "fechados": setor.fechados,
            "arquivados": setor.arquivados,

            "media": (round(setor.media_avaliacao, 2)
                if setor.media_avaliacao is not None
                else None
            ),

            "total_avaliacoes": setor.total_avaliacoes,

            "notas": [
                setor.nota_1,
                setor.nota_2,
                setor.nota_3,
                setor.nota_4,
                setor.nota_5,
            ],
        })

    return {
        "setores": dados_setores,
    }


def estatisticas_funcionario(usuario):

    chamados = Chamado.objects.filter(responsavel=usuario, status__in=[Chamado.Status.FECHADO, Chamado.Status.ARQUIVADO], avaliacao__isnull=False, empresa=usuario.empresa)

    resumo = chamados.aggregate(media=Avg("avaliacao"), total=Count("id"))

    distribuicao = chamados.values("avaliacao").annotate(quantidade = Count("id")).order_by("avaliacao")

    notas = {i: 0 for i in range(1, 6)}

    for item in distribuicao:
        notas[item["avaliacao"]] = item["quantidade"]

    return {
        "media": (round(resumo["media"], 2)
            if resumo["media"] is not None
            else None
        ),

        "total": resumo["total"],

        "notas": [
            notas[1],
            notas[2],
            notas[3],
            notas[4],
            notas[5],
        ],
    }