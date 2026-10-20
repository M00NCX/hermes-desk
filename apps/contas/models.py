from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.core.validators import RegexValidator

# Create your models here.

# Gerenciador para criar usuários personalizados
class UsuarioManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('O email é obrigatório')
        email = self.normalize_email(email)
        usuario = self.model(email=email, **extra_fields)
        usuario.set_password(password)
        usuario.save(using=self._db)
        return usuario
    
    # Criar um super usuario via linha de comando com essa função usando o comando: python manage.py createsuperuser
    # Fiz com base em um tutorial do youtube: https://www.youtube.com/watch?v=v81CvcXtM_A
    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('tipo', 'ADMIN')

        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser deve ter is_superuser=True')
        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser deve ter is_staff=True')
    
        return self.create_user(email, password, **extra_fields)


# Não achei validador de telefone e CNPJ no Django, então criei um regex.

# Regex para validar números de telefone no formato (XX) XXXX-XXXX ou (XX) XXXXX-XXXX
telefone_validator = RegexValidator(
    regex=r'^\(\d{2}\) \d{4,5}-\d{4}$',
    message="O número de telefone deve estar no formato (XX) XXXX-XXXX ou (XX) XXXXX-XXXX."
)
# Regex para validar CNPJ no formato XX.XXX.XXX/XXXX-XX
cnpj_validator = RegexValidator(
    regex=r'^\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}$',
    message="O CNPJ deve estar no formato XX.XXX.XXX/XXXX-XX."
)

# Modelo da Empresa
class Empresa(models.Model):
    class tipoUnidade(models.TextChoices):
        MATRIZ = "MATRIZ", "Matriz"
        FILIAL = "FILIAL", "Filial"
    nome = models.CharField(max_length=100)
    cnpj = models.CharField(max_length=18, unique=True, validators=[cnpj_validator])
    email = models.EmailField(null=True, blank=True)
    telefone = models.CharField(max_length=15, blank=True, null=True, validators=[telefone_validator])
    tipo_unidade = models.CharField(max_length=20, choices=tipoUnidade.choices, default=tipoUnidade.FILIAL)
    data_cadastro = models.DateTimeField(auto_now_add=True)
    matriz = models.ForeignKey('self', on_delete=models.PROTECT, null=True, blank=True, related_name='filiais')

    def __str__(self):
        return self.nome

# Modelo para criar usuários personalizados
class Usuario(AbstractUser):
    class setor(models.TextChoices):
        RH = "RH", "Recursos Humanos"
        TI = "TI", "Tecnologia da Informação"
        SERVICOS_GERAIS = "SERVICOS_GERAIS", "Serviços Gerais"
        FINANCEIRO = "FINANCEIRO", "Financeiro"
        SEGURANCA = "SEGURANCA", "Segurança"
    email = models.EmailField(unique=True)
    nome = models.CharField(max_length=100)
    telefone = models.CharField(max_length=15,blank=True,null=True,validators=[telefone_validator])
    tipo = models.CharField(max_length=20,choices=[("ADMIN", "Administrador"), ("CLIENTE", "Cliente"), ("ATENDENTE", "Atendente")], default="CLIENTE")
    empresa = models.ForeignKey(Empresa,on_delete=models.PROTECT, null=True,blank=True)
    setor = models.CharField(max_length=20, choices=setor.choices)

    username = None

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []

    objects = UsuarioManager()

    def __str__(self):
        return self.email


# obs: fiquei na dúvida se o usuário teria uma empresa associada a ele, então coloquei a empresa como opcional.