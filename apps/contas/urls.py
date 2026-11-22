from django.urls import path
from . import views

urlpatterns = [
    path("", views.inicio_view, name="inicio"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path('criar_usuario/', views.criar_usuario, name='criar_usuario'),
    path('criar_empresa/', views.criar_empresa, name='criar_empresa'),
]