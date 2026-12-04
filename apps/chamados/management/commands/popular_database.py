import random

from django.contrib.auth.hashers import make_password
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from faker import Faker

from apps.chamados.models import Anexo, Chamado, Historico, Mensagem, servicos_do_setor
from apps.contas.models import Empresa, Setor, Usuario
from apps.notificacoes.models import Notificacao

SETORES = Setor.values
TIPOS_CHAMADO = Chamado.Tipo.values
STATUS_CHAMADO = Chamado.Status.values
PRIORIDADES = Chamado.Prioridade.values

N_EMPRESAS = 5
FUNCIONARIOS_POR_EMPRESA = 10
N_CHAMADOS = 150
SENHA_TESTE = "senha123"

# O Faker em pt_BR não traduz sentence() e paragraph(): esses métodos caem no latim.
# Título e descrição saem de frases prontas, já em português.
CHAMADOS_EXEMPLO = [
    ("Impressora não imprime", "A impressora do setor parou de imprimir. Os documentos ficam na fila e não saem no papel."),
    ("Computador não liga", "O computador da mesa não dá sinal de vídeo ao apertar o botão de ligar. O cabo de força já foi verificado."),
    ("Esqueci a senha do e-mail", "Não consigo acessar o e-mail corporativo. A senha foi alterada ontem e o sistema não aceita a nova."),
    ("Internet lenta na sala", "A conexão cai várias vezes durante o expediente e os sistemas internos demoram para abrir."),
    ("Sistema de ponto fora do ar", "O relógio de ponto não registra a entrada. A tela fica carregando e depois mostra erro."),
    ("Cadastro de novo funcionário", "Precisamos cadastrar um funcionário admitido esta semana, com acesso ao e-mail e ao crachá."),
    ("Pedido de folga", "Solicito folga no dia combinado com a chefia. O período já foi alinhado com o gestor da equipe."),
    ("Dúvida no holerite", "O valor do holerite deste mês não confere com o salário combinado. Preciso de uma conferência."),
    ("Solicitação de crachá", "O crachá antigo foi danificado e a catraca não lê mais. Preciso de uma segunda via."),
    ("Ar-condicionado com vazamento", "O ar-condicionado da sala está pingando em cima das mesas e o ambiente não esfria."),
    ("Lâmpada queimada no corredor", "O corredor do andar ficou escuro. Duas lâmpadas queimaram e o movimento no fim do dia fica ruim."),
    ("Porta da sala não tranca", "A fechadura da sala de reunião não fecha por completo. A porta abre com um empurrão."),
    ("Compra de material de escritório", "O estoque de papel, caneta e toner acabou. Segue a lista do que precisa ser comprado."),
    ("Erro ao emitir nota fiscal", "Ao emitir a nota, o sistema apresenta uma mensagem de falha e o documento não é gerado."),
    ("Relatório financeiro não abre", "O relatório mensal abre em branco. Ontem os números apareciam normalmente."),
    ("Mouse e teclado com defeito", "O mouse não responde aos cliques e algumas teclas do teclado falham no meio da digitação."),
    ("Acesso negado ao sistema", "Meu usuário perdeu acesso ao sistema interno. A mensagem na tela diz que a permissão foi recusada."),
    ("Câmera do corredor sem imagem", "A câmera da entrada não mostra imagem no monitoramento desde o início do turno."),
    ("Alarme disparando sem motivo", "O alarme da recepção dispara sozinho no fim da tarde, mesmo com a porta fechada."),
    ("Solicitação de uniforme", "Preciso de uniforme novo. O atual rasgou durante o trabalho e não dá mais para usar."),
    ("Vazamento na copa", "A pia da copa está vazando por baixo do balcão. O chão fica molhado e escorregadio."),
    ("Cadeira quebrada na estação", "A cadeira da estação de trabalho quebrou o encosto e não dá para sentar com segurança."),
    ("Falha no backup dos arquivos", "A cópia de segurança da pasta compartilhada não concluiu na noite passada."),
    ("Tela azul ao abrir o programa", "O computador reinicia com tela azul sempre que abrimos o programa usado pelo setor."),
    ("Solicitação de acesso à pasta", "Preciso de permissão de leitura na pasta compartilhada do projeto. Hoje o acesso é negado."),
    ("Reembolso de despesa de viagem", "Envio as notas da viagem da semana passada para lançamento e reembolso."),
    ("Atualização do cadastro bancário", "Mudei de conta para o pagamento. Seguem os dados novos para atualizar no cadastro."),
    ("Extintor com validade vencida", "O extintor ao lado da escada está com a validade vencida e precisa ser trocado."),
    ("Catraca não libera a entrada", "A catraca da portaria não reconhece o crachá de dois funcionários no turno da manhã."),
    ("Projetor da sala de reunião", "O projetor liga, mas não mostra a imagem do notebook. O cabo HDMI já foi trocado."),
]

MENSAGENS = [
    "Olá, pode me dar uma posição sobre esse chamado?",
    "Já verificamos por aqui e o problema continua.",
    "Conseguimos reproduzir o erro. Vamos seguir com o atendimento.",
    "Pode confirmar o número da sala e o horário em que isso aconteceu?",
    "O responsável já foi acionado e retorna ainda hoje.",
    "Testei novamente agora e o sistema voltou a funcionar.",
    "Encaminhei o caso para o setor responsável.",
    "Preciso de mais um detalhe para concluir o atendimento.",
    "A peça necessária foi solicitada. Aviso assim que chegar.",
    "Obrigado pelo retorno. Pode encerrar o chamado.",
    "O problema voltou a aparecer depois do almoço.",
    "Segue o que foi combinado com a chefia da área.",
]

HISTORICOS = [
    "Chamado aberto pelo solicitante.",
    "Atendimento assumido pelo responsável.",
    "Status do chamado atualizado.",
    "Prioridade revisada após contato com o setor.",
    "Solicitante incluído na conversa do chamado.",
    "Registro atualizado com as informações recebidas.",
]

NOTIFICACOES = [
    "Você recebeu uma nova mensagem no chamado.",
    "O status do seu chamado foi atualizado.",
    "Há uma atualização no chamado que você acompanha.",
    "O responsável registrou um retorno no chamado.",
    "O prazo do chamado foi informado.",
]

ANEXOS_TEXTO = [
    "Foto do equipamento com o defeito informado no chamado.",
    "Print da mensagem de erro exibida na tela.",
    "Lista de materiais solicitados pelo setor.",
    "Cópia do comprovante enviado pelo solicitante.",
    "Observação complementar anexada ao atendimento.",
]


def telefone_br(fake):
    return f"({fake.numerify('##')}) {fake.numerify('9####-####')}"


class Command(BaseCommand):
    help = "Popula o banco com empresas, funcionários e chamados de teste usando o Faker."

    @transaction.atomic
    def handle(self, *args, **options):
        fake = Faker("pt_BR")
        Faker.seed(42)
        random.seed(42)

        # A mesma senha vale para todos os usuários de teste. O hash é caro,
        # então ele é calculado uma vez e copiado para cada registro.
        senha_hash = make_password(SENHA_TESTE)

        empresas = [self._criar_empresa(fake) for _ in range(N_EMPRESAS)]

        usuarios = []
        for empresa in empresas:
            # Conta de acesso da empresa (mesmo e-mail cadastrado na empresa)
            usuarios.append(self._criar_usuario(
                email=empresa.email, nome=empresa.nome, telefone=empresa.telefone,
                tipo=Usuario.Tipo.EMPRESA, empresa=empresa, setor="", senha_hash=senha_hash,
            ))
            # Funcionários distribuídos entre os setores (cada setor fica com pelo menos um)
            for indice in range(FUNCIONARIOS_POR_EMPRESA):
                usuarios.append(self._criar_usuario(
                    email=Usuario.objects.normalize_email(fake.unique.email()),
                    nome=fake.name()[:100], telefone=telefone_br(fake),
                    tipo=Usuario.Tipo.FUNCIONARIO, empresa=empresa,
                    setor=SETORES[indice % len(SETORES)], senha_hash=senha_hash,
                ))

        total_mensagens = 0
        for _ in range(N_CHAMADOS):
            empresa = random.choice(empresas)
            da_empresa = [usuario for usuario in usuarios if usuario.empresa_id == empresa.id]
            solicitante = random.choice(da_empresa)

            # 1. Destino: setor -> funcionário do setor -> serviço do setor
            setor = random.choice(SETORES)
            do_setor = [u for u in da_empresa if u.setor == setor and u.id != solicitante.id]
            if not do_setor:
                continue
            responsavel = random.choice(do_setor)
            servico = random.choice(servicos_do_setor(setor))[0]

            titulo, descricao = random.choice(CHAMADOS_EXEMPLO)
            chamado = Chamado.objects.create(
                setor=setor,
                responsavel=responsavel,
                servico=servico,
                titulo=titulo,
                descricao=descricao,
                tipo=random.choice(TIPOS_CHAMADO),
                status=random.choice(STATUS_CHAMADO),
                prioridade=random.choice(PRIORIDADES),
                prazo=fake.date_between(start_date="-30d", end_date="+60d"),
                empresa=empresa,
                solicitante=solicitante,
            )

            for _ in range(random.randint(1, 3)):
                Mensagem.objects.create(
                    chamado=chamado,
                    autor=random.choice([solicitante, responsavel]),
                    mensagem=random.choice(MENSAGENS),
                )
                total_mensagens += 1

            Historico.objects.create(
                chamado=chamado,
                usuario=responsavel,
                descricao=random.choice(HISTORICOS),
            )
            Notificacao.objects.create(
                usuario=solicitante,
                chamado=chamado,
                mensagem=random.choice(NOTIFICACOES),
                lida=random.choice([True, False]),
            )

            anexo = Anexo(chamado=chamado, enviado_por=solicitante)
            anexo.arquivo.save(
                f"chamado-{chamado.id}.txt",
                ContentFile(random.choice(ANEXOS_TEXTO).encode("utf-8")),
                save=True,
            )

        total_chamados = Chamado.objects.filter(empresa__in=empresas).count()
        self.stdout.write(self.style.SUCCESS(
            f"Banco populado: {len(empresas)} empresas, {len(usuarios)} usuários, "
            f"{total_chamados} chamados e {total_mensagens} mensagens."
        ))
        self.stdout.write(f"Login da empresa = e-mail da empresa. Senha de todos os usuários de teste: {SENHA_TESTE}")
        for empresa in empresas:
            self.stdout.write(f"  {empresa.nome}: {empresa.email}")

    def _criar_empresa(self, fake):
        empresa = Empresa(
            nome=fake.company()[:100],
            cnpj=fake.unique.cnpj(),
            email=fake.unique.company_email(),
            telefone=telefone_br(fake),
        )
        empresa.full_clean()
        empresa.save()
        return empresa

    def _criar_usuario(self, senha_hash, **dados):
        usuario = Usuario(password=senha_hash, **dados)
        usuario.full_clean()
        usuario.save()
        return usuario
