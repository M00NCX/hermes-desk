
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter


class HermesSocialAccountAdapter(DefaultSocialAccountAdapter):

    def is_open_for_signup(self, request, sociallogin):
        return False
#somente usuários  cadastrados podem entrar com google
