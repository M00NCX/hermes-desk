from django.urls import path
from . import views

urlpatterns = [
    path("", views.lista_notificacoes, name="lista_notificacoes"),
    path("<int:notificacao_id>/lida/", views.marcar_lida, name="marcar_lida"),
]