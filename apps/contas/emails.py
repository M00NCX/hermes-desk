from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode


# Gera o link de "finalize sua conta". O token é o mesmo usado pelo Django no
# "esqueci minha senha": deixa de valer quando a senha é definida ou após PASSWORD_RESET_TIMEOUT.
def link_finalizar_conta(request, usuario):
    uid = urlsafe_base64_encode(force_bytes(usuario.pk))
    token = default_token_generator.make_token(usuario)
    caminho = reverse("finalizar_conta", kwargs={"uidb64": uid, "token": token})
    return request.build_absolute_uri(caminho)


def enviar_convite(request, usuario):
    link = link_finalizar_conta(request, usuario)
    mensagem = render_to_string("contas/email_convite.txt", {"usuario": usuario, "link": link})
    send_mail(
        subject="Hermes Desk - Finalize sua conta",
        message=mensagem,
        from_email=None,
        recipient_list=[usuario.email],
    )
    # No terminal o e-mail sai codificado (por causa dos acentos) e o link fica quebrado em duas linhas
    if settings.DEBUG:
        print(f"\n>>> Link para finalizar a conta de {usuario.email}:\n{link}\n")
