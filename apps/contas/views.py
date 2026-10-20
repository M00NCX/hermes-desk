from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.shortcuts import redirect, render
from django.contrib import messages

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