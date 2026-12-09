from django.urls import path
from . import views
from django.contrib.auth import views as auth_views

urlpatterns = [
    path("", views.inicio_view, name="inicio"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("finalizar-conta/<uidb64>/<token>/", views.finalizar_conta, name="finalizar_conta"),
    path("funcionarios/", views.lista_funcionarios, name="lista_funcionarios"),
    path("funcionarios/novo/", views.criar_funcionario, name="criar_funcionario"),
    path("funcionarios/<int:usuario_id>/editar/", views.editar_funcionario, name="editar_funcionario"),
    path("funcionarios/<int:usuario_id>/reenviar-convite/", views.reenviar_convite, name="reenviar_convite"),
    path('setores/', views.lista_setores, name='lista_setores'),
    path('setores/novo/', views.criar_setor, name='criar_setor'),
    path('setores/<int:pk>/editar/', views.editar_setor, name='editar_setor'),
    path('setores/<int:pk>/excluir/', views.excluir_setor, name='excluir_setor'),
    path('redefinir-senha/', views.redefinir_senha, name='redefinir_senha'),
    path('redefinir-senha/enviada/', views.redefinir_senha_enviada, name='redefinir_senha_enviada'),
    path('redefinir-senha/<uidb64>/<token>/',views.nova_senha, name='nova_senha'),
    path('redefinir-senha/sucesso/', views.senha_redefinida, name='senha_redefinida'),
    path("perfil/", views.perfil_usuario, name="perfil_usuario"),
    path("perfil/senha/", views.alterar_senha, name="alterar_senha"),
]
