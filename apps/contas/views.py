from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.shortcuts import redirect, render
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.contrib import messages
from .models import Empresa, Usuario
from .forms import UsuarioForm, EmpresaForm
import logging
import os

# Create your views here.

def login_view(request):
    if request.method == "POST":
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            messages.success(request, "Login realizado.")
            return redirect("inicio")
        messages.error(request, "E-mail ou senha incorretos.")
    else:
        form = AuthenticationForm(request)
    return render(request, "contas/login.html", {"form": form})

def logout_view(request):
    if request.method == "POST":
        logout(request)
        messages.success(request, "Logout realizado.")
    return redirect("login")

def inicio_view(request):
    return render(request, "contas/inicio.html")

@login_required
def criar_usuario(request):
    if request.user.tipo != "ADMIN":
        raise PermissionDenied
    
    if request.method == 'POST':
        form = UsuarioForm(request.POST)
        if form.is_valid():
            usuario = form.save(commit=False)
            usuario.set_password(request.POST.get('password'))
            usuario.save()
            return redirect('criar_usuario')
        else:
            messages.error(request, "Erro ao criar usuario.")
    else:
        form = UsuarioForm()
    return render(request, 'contas/criar_usuario.html', {'form': form})

@login_required
def criar_empresa(request):
    if request.user.tipo != "ADMIN":
        raise PermissionDenied
    
    if request.method == 'POST':
        form = EmpresaForm(request.POST)
        if form.is_valid():
            empresa = form.save(commit=False)
            empresa.save()
            return redirect('criar_empresa')
        else:
            messages.error(request, "Erro ao cadastrar empresa.")
    else:
        form = EmpresaForm()
    return render(request, 'contas/criar_empresa.html', {'form': form})