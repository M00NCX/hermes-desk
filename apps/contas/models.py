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
        # Sem senha, o usuário fica "pendente" até finalizar a conta pelo link do e-mail
        if password:
            usuario.set_password(password)
        else:
            usuario.set_unusable_password()
        usuario.save(using=self._db)
        return usuario
    
    # Criar um super usuario via linha de comando com essa função usando o comando: python manage.py createsuperuser
    # Fiz com base em um tutorial do youtube: https://www.youtube.com/watch?v=v81CvcXtM_A
    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('tipo', Usuario.Tipo.ADMIN)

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

# Modelo da Empresa (cadastrada por nós no Django Admin)
class Empresa(models.Model):
    nome = models.CharField(max_length=100)
    cnpj = models.CharField(max_length=18, unique=True, validators=[cnpj_validator])
    # E-mail que recebe o acesso da empresa ao sistema
    email = models.EmailField(unique=True)
    telefone = models.CharField(max_length=15, blank=True, null=True, validators=[telefone_validator])
    ativa = models.BooleanField(default=True)
    data_cadastro = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.nome

# Modelo de setor, já que cada empresa pode ter seus próprios setores
class Setor(models.Model):
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name="setores")
    nome = models.CharField(max_length=100)
    ativo = models.BooleanField(default=True)

    class Meta:
        ordering = ["nome"]
        unique_together = ["empresa", "nome"]
        verbose_name = "Setor"
        verbose_name_plural = "Setores"

    def __str__(self):
        return f"{self.nome} - {self.empresa.nome}"

# Modelo para criar usuários personalizados
class Usuario(AbstractUser):
    class Tipo(models.TextChoices):
        ADMIN = "ADMIN", "Administrador do sistema"
        EMPRESA = "EMPRESA", "Empresa"
        FUNCIONARIO = "FUNCIONARIO", "Funcionário"

    email = models.EmailField(unique=True)
    nome = models.CharField(max_length=100)
    telefone = models.CharField(max_length=15,blank=True,null=True,validators=[telefone_validator])
    tipo = models.CharField(max_length=20, choices=Tipo.choices, default=Tipo.FUNCIONARIO)
    empresa = models.ForeignKey(Empresa, on_delete=models.PROTECT, null=True, blank=True, related_name="usuarios")
    setor = models.ForeignKey(Setor, on_delete=models.PROTECT, null=True, blank=True, related_name="usuarios")

    username = None

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []

    objects = UsuarioManager()

    def __str__(self):
        return self.nome or self.email

    @property
    def is_empresa(self):
        return self.tipo == self.Tipo.EMPRESA

    @property
    def is_funcionario(self):
        return self.tipo == self.Tipo.FUNCIONARIO

    @property
    def conta_finalizada(self):
        return self.has_usable_password()
