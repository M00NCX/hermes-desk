from django.urls import path
from . import views

urlpatterns = [
    path('', views.lista_chamados, name='lista_chamados'),
    path('anexos/<int:anexo_id>/baixar/', views.baixar_anexo, name='baixar_anexo'),
    path('novo/', views.criar_chamado, name='criar_chamado'),
    path('<int:chamado_id>/', views.detalhes_chamado, name='detalhes_chamado'),
    path('<int:chamado_id>/criar_mensagem/', views.criar_mensagem, name='criar_mensagem'),
    path('<int:chamado_id>/criar_anexo/', views.criar_anexo, name='criar_anexo'),
    path('<int:chamado_id>/atualizar_chamado/', views.atualizar_chamado, name='atualizar_chamado'),
    path('servicos/', views.lista_servicos, name='lista_servicos'),
    path('servicos/novo/', views.criar_servico, name='criar_servico'),
    path('servicos/<int:pk>/editar/', views.editar_servico, name='editar_servico'),
    path('servicos/<int:pk>/excluir/', views.excluir_servico, name='excluir_servico'),
    path('<int:chamado_id>/aceitar/', views.aceitar_chamado, name='aceitar_chamado'),
    path("chamado/<int:chamado_id>/avaliar/", views.avaliar_chamado, name="avaliar_chamado"),
]