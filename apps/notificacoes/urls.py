from django.urls import path
from . import views

urlpatterns = [
    path("", views.lista_notificacoes, name="lista_notificacoes"),
    path("<int:notificacao_id>/", views.abrir_notificacao, name="abrir_notificacao"),
    path("marcar-todas/", views.marcar_todas_lidas, name="marcar_todas_lidas"),
    path("marcar-como-lida/<int:notificacao_id>/", views.marcar_como_lida, name="marcar_como_lida"),
]
