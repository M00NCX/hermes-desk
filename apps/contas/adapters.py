from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from allauth.account.adapter import DefaultAccountAdapter

from allauth.core.exceptions import ImmediateHttpResponse
from django.contrib import messages
from django.shortcuts import redirect

class HermesSocialAccountAdapter(DefaultSocialAccountAdapter):

    def is_open_for_signup(self, request, sociallogin):
        return False
#somente usuários  cadastrados podem entrar com google
class HermesAccountAdapter(DefaultAccountAdapter):


    def is_open_for_signup(self, request):
        return False
    
    def pre_social_login(self, request, sociallogin):
        empresa = getattr(sociallogin.user, "empresa", None)
        if empresa and not empresa.ativa:
            messages.error(request, "O acesso desta empresa está desativado.")
            raise ImmediateHttpResponse(redirect("login"))


