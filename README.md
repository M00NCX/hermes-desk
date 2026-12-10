# Hermes Desk

Sistema web de chamados internos. Cada empresa cadastrada no Hermes Desk organiza setores, funcionários e tipos de serviço, e os funcionários abrem, aceitam e acompanham chamados dentro da própria empresa.

O projeto foi feito com **Django 6.1** e **Python 3.13**. Em desenvolvimento o banco é SQLite. Em produção o banco é PostgreSQL.

## O que o sistema faz

- Cadastra empresas pelo Django Admin e envia um convite para a empresa definir a senha.
- A empresa cadastra setores, serviços e funcionários. Cada funcionário recebe o mesmo convite.
- Qualquer usuário da empresa (conta da empresa ou funcionário) abre um chamado para um funcionário de um setor.
- O responsável aceita o chamado, troca mensagens e anexos, e atualiza o status.
- O solicitante avalia o atendimento quando o chamado é concluído.
- A tela inicial mostra contadores e, para a empresa e para o funcionário, gráficos filtráveis por período.

Três papéis usam o sistema:

| Papel                           | Como entra                                            | O que faz                                                                                                                 |
| ------------------------------- | ----------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------- |
| **Administrador** (`ADMIN`)     | `createsuperuser` ou Django Admin                     | Cadastra e ativa/desativa empresas. O login da aplicação redireciona esse usuário para `/admin/`.                         |
| **Empresa** (`EMPRESA`)         | Criada automaticamente ao salvar uma empresa no admin | Gerencia setores, serviços e funcionários. Vê todos os chamados da empresa e as estatísticas. Também pode abrir chamados. |
| **Funcionário** (`FUNCIONARIO`) | Cadastrado pela empresa                               | Abre chamados e atende os que recebe. Vê só o que abriu ou o que é responsável.                                           |

Uma empresa marcada como inativa no admin impede o login de todos os usuários ligados a ela, inclusive pelo Google.

## Como funciona

### Entrada no sistema

1. O administrador cadastra a empresa em `/admin/` (nome, CNPJ, e-mail e telefone).
2. Ao salvar, o sistema cria um usuário do tipo `EMPRESA` com o e-mail da empresa e envia o e-mail **Finalize sua conta**.
3. A empresa abre o link, informa o telefone (opcional) e define a senha. O link usa o token padrão do Django, vale **3 dias** e deixa de valer depois que a senha é definida.
4. Depois de entrar, a empresa cadastra setores, os serviços de cada setor e os funcionários. O funcionário é criado sem senha e recebe o mesmo convite para defini-la.
5. Depois de finalizar a conta, o funcionário entra com e-mail e senha.

Sem SMTP configurado, os e-mails aparecem no terminal do servidor. Com `DEBUG=True`, o link de finalização de conta é impresso na íntegra, para o primeiro acesso em ambiente local.

Na tela de login, **Redefinir senha** envia as instruções por e-mail. O e-mail de acesso permanece o mesmo depois do cadastro. Nome, telefone e senha são alterados em **Perfil**.

O login com Google (django-allauth) autentica somente e-mails já cadastrados. Novos usuários entram pelo convite.

### Ciclo de um chamado

1. O solicitante escolhe **setor**, **funcionário daquele setor** e **serviço daquele setor**, e preenche título, tipo, prioridade, detalhes, prazo e anexos.
2. O chamado é aberto com status **Novo**. O responsável recebe notificação e e-mail.
3. Só o responsável **aceita** o chamado. O status passa para **Aberto**.
4. Solicitante e responsável trocam mensagens e anexos. Só o responsável muda o status.
5. Quando o status vai para **Concluído**, o solicitante pode avaliar de 1 a 5 estrelas, com comentário opcional. A avaliação é única.
6. Um chamado **Arquivado** não aceita mensagem nem anexo novo.

Status possíveis: Novo, Aberto, Em andamento, Concluído e Arquivado.

Tipos: Solicitação, Dúvida, Acesso, Melhoria, Problema e Outro.

Prioridades: Baixa, Média e Alta.

O número do chamado é sequencial **por empresa** (`#1`, `#2`, …) e não se repete dentro dela.

### Quem vê o quê

A função `chamados_do_usuario` em `apps/chamados/models.py` define o recorte:

- administrador do sistema vê todos os chamados;
- conta da empresa vê todos os chamados da sua empresa;
- funcionário vê os chamados que abriu ou dos quais é responsável.

Download de anexo, detalhe, mensagem e histórico passam por esse mesmo recorte. Um usuário não baixa arquivo de chamado que não pode ver.

Setor e serviço não são apagados se ainda houver funcionário ou chamado ligado a eles (`PROTECT`).

## Organização

```
hermes-desk/
├── manage.py
├── requirements.txt
├── build.sh                 # collectstatic + migrate (deploy no Render)
├── render.yaml
├── setup/                   # projeto Django (settings, urls, wsgi)
├── templates/base.html      # layout, menu lateral e mensagens
├── static/                  # CSS, ícone, logo e máscaras do admin
├── apps/
│   ├── contas/              # empresa, setor, usuário, login e perfil
│   ├── chamados/            # serviço, chamado, mensagem, anexo, histórico
│   └── notificacoes/        # avisos internos
└── media/                   # anexos locais 
```

Cada app segue o padrão Django: `models.py`, `forms.py`, `views.py`, `urls.py`, `admin.py`, `templates/` e `migrations/`.

| App            | Responsabilidade                                                                                                |
| -------------- | --------------------------------------------------------------------------------------------------------------- |
| `contas`       | Usuário customizado (login por e-mail), empresa, setor, convite, redefinição de senha, perfil e painel inicial. |
| `chamados`     | Serviços, abertura e acompanhamento de chamados, anexos e armazenamento.                                        |
| `notificacoes` | Avisos por usuário, lista, contador no menu e marcação de leitura.                                              |

O menu lateral (`templates/base.html`) mostra Início, Chamados, Notificações e Perfil para qualquer usuário autenticado. Setores, Serviços e Funcionários aparecem para a conta da empresa.

A interface usa Tailwind CSS, carregado por CDN. As cores do layout estão em `base.html`.

## Models

### `apps.contas`

**`Empresa`** — organização atendida pelo sistema, cadastrada no admin.

| Campo           | Detalhe                                         |
| --------------- | ----------------------------------------------- |
| `nome`          | até 100 caracteres                              |
| `cnpj`          | único, formato `XX.XXX.XXX/XXXX-XX`             |
| `email`         | único; vira o login da conta da empresa         |
| `telefone`      | opcional, `(XX) XXXX-XXXX` ou `(XX) XXXXX-XXXX` |
| `ativa`         | se falsa, ninguém da empresa entra              |
| `data_cadastro` | preenchida na criação                           |

**`Setor`** — pertence a uma empresa. O par `(empresa, nome)` é único. `ativo` esconde o setor das listagens de abertura de chamado. Excluir a empresa apaga os setores (`CASCADE`).

**`Usuario`** — substitui o usuário padrão do Django (`AUTH_USER_MODEL = contas.Usuario`). Não há campo `username`: o identificador é o `email`.

| Campo              | Detalhe                                           |
| ------------------ | ------------------------------------------------- |
| `email`            | único, usado no login                             |
| `nome`, `telefone` | telefone com o mesmo validador da empresa         |
| `tipo`             | `ADMIN`, `EMPRESA` ou `FUNCIONARIO`               |
| `empresa`          | obrigatória para empresa e funcionário; `PROTECT` |
| `setor`            | usado pelo funcionário; `PROTECT`                 |

`conta_finalizada` indica que o usuário já definiu uma senha. Enquanto o convite não é aceito, a conta permanece sem senha e o funcionário não entra na lista de responsáveis na abertura de um chamado.

`UsuarioManager.create_superuser` grava `tipo=ADMIN`, `is_staff` e `is_superuser`.

### `apps.chamados`

**`Servico`** — tipo de atendimento de um setor (o par `setor` + `nome` é único). Excluir o setor apaga os serviços.

**`Chamado`**

| Campo                                                | Detalhe                                    |
| ---------------------------------------------------- | ------------------------------------------ |
| `setor`, `responsavel`, `servico`                    | destino; todos `PROTECT`                   |
| `titulo`, `tipo`, `prioridade`, `descricao`, `prazo` | dados preenchidos na abertura              |
| `status`                                             | começa em `NOVO`                           |
| `empresa`, `solicitante`                             | preenchidos pela view, não pelo formulário |
| `numero`                                             | sequencial por empresa, gerado no `save`   |
| `data_abertura`, `atualizado_em`, `data_fechamento`  | datas do ciclo                             |
| `avaliacao`, `comentario_avaliacao`                  | nota de 1 a 5, só depois de concluído      |

Ordenação padrão: mais recentes primeiro. Unicidade: `(empresa, numero)`.

**`Mensagem`** — texto de um autor em um chamado, em ordem cronológica.

**`Anexo`** — arquivo (`FileField` em `anexos/`), quem enviou e quando. `nome_arquivo` devolve só o nome, sem o caminho.

**`Historico`** — linha do tempo (chamado criado, aceito, status alterado, anexo enviado, avaliação registrada).

### `apps.notificacoes`

**`Notificacao`** — `usuario`, `chamado`, `mensagem`, `lida` (padrão falso) e `data`. É apagada junto com o usuário ou com o chamado.

## Forms

### `apps/contas/forms.py`

| Form                    | Uso                                                                                                           |
| ----------------------- | ------------------------------------------------------------------------------------------------------------- |
| `LoginForm`             | Login do Django. Recusa o acesso se a empresa do usuário estiver inativa.                                     |
| `FuncionarioForm`       | Nome, e-mail, setor e telefone. O setor só lista setores ativos da empresa. Na edição, o e-mail fica travado. |
| `EditarFuncionarioForm` | O mesmo, mais `is_active` (conta ativa).                                                                      |
| `FinalizarContaForm`    | Telefone e senha nova, na tela do link do convite.                                                            |
| `SetorForm`             | Nome do setor. A empresa é gravada na view.                                                                   |
| `PerfilForm`            | Nome e telefone do próprio usuário.                                                                           |

A troca de senha com a sessão ativa usa o `PasswordChangeForm` do Django. A redefinição por e-mail usa as views `PasswordReset` do framework.

### `apps/chamados/forms.py`

| Form                   | Uso                                                                                                                                                                                                                                                                                                                                                               |
| ---------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `ChamadoForm`          | Abertura do chamado. Lista só funcionários ativos, da mesma empresa, com conta já finalizada, e exclui o próprio solicitante. Serviço e funcionário precisam ser do setor escolhido. Prazo não pode ser anterior a hoje. `anexos` aceita vários arquivos. `dados_destino()` monta o JSON que o template usa para filtrar funcionário e serviço ao trocar o setor. |
| `StatusChamadoForm`    | Só o campo `status`, usado pelo responsável.                                                                                                                                                                                                                                                                                                                      |
| `AvaliacaoChamadoForm` | Nota (rádio) e comentário.                                                                                                                                                                                                                                                                                                                                        |
| `MensagemForm`         | Texto da conversa.                                                                                                                                                                                                                                                                                                                                                |
| `AnexoForm`            | Um arquivo enviado depois, na tela de detalhes.                                                                                                                                                                                                                                                                                                                   |
| `ServicoForm`          | Setor (ativos da empresa) e nome.                                                                                                                                                                                                                                                                                                                                 |

## Visões e rotas

Rotas globais em `setup/urls.py`: admin em `/admin/`, contas na raiz, chamados em `/chamados/`, notificações em `/notificacoes/`. Os caminhos `/accounts/login/`, `/accounts/signup/` e `/accounts/password/reset/` do allauth redirecionam para as telas próprias do projeto. O restante de `/accounts/` fica com o allauth (login Google).

### Contas (`apps/contas/views.py`)

| Rota                                   | Nome                      | Visão                                              | Quem acessa    |
| -------------------------------------- | ------------------------- | -------------------------------------------------- | -------------- |
| `/login/`                              | `login`                   | `login_view`                                       | público        |
| `/logout/`                             | `logout`                  | `logout_view`                                      | POST           |
| `/`                                    | `inicio`                  | `inicio_view`                                      | autenticado    |
| `/finalizar-conta/<uidb64>/<token>/`   | `finalizar_conta`         | `finalizar_conta`                                  | link do e-mail |
| `/redefinir-senha/`                    | `redefinir_senha`         | pede o e-mail                                      | público        |
| `/redefinir-senha/enviada/`            | `redefinir_senha_enviada` | confirma o envio                                   | público        |
| `/redefinir-senha/<uidb64>/<token>/`   | `nova_senha`              | define a senha nova                                | link do e-mail |
| `/redefinir-senha/sucesso/`            | `senha_redefinida`        | confirmação                                        | público        |
| `/perfil/`                             | `perfil_usuario`          | ver e editar nome e telefone                       | autenticado    |
| `/perfil/senha/`                       | `alterar_senha`           | troca a senha sem deslogar                         | autenticado    |
| `/funcionarios/`                       | `lista_funcionarios`      | lista paginada (10)                                | empresa        |
| `/funcionarios/novo/`                  | `criar_funcionario`       | cadastra e dispara o convite                       | empresa        |
| `/funcionarios/<id>/editar/`           | `editar_funcionario`      | edita dados e ativa/desativa                       | empresa        |
| `/funcionarios/<id>/reenviar-convite/` | `reenviar_convite`        | reenvia o link se a conta ainda não foi finalizada | empresa        |
| `/setores/`                            | `lista_setores`           | lista paginada (10)                                | empresa        |
| `/setores/novo/`                       | `criar_setor`             | cria setor da empresa                              | empresa        |
| `/setores/<pk>/editar/`                | `editar_setor`            | edita o nome                                       | empresa        |
| `/setores/<pk>/excluir/`               | `excluir_setor`           | apaga, ou avisa se houver vínculo                  | empresa        |

`inicio_view` monta os contadores (abertos, em andamento, concluídos, arquivados e recebidos em aberto). Para a conta da empresa, `estatisticas_empresa` agrupa chamados e avaliações por setor e por serviço, e lista atrasados. Para o funcionário, `estatisticas_funcionario` mostra média das notas, concluídos, atrasados, série mensal e quantidade por serviço. Os dois aceitam `data_inicio` e `data_fim`; a empresa também filtra por `setor`.

### Chamados (`apps/chamados/views.py`)

| Rota                                | Nome                | Visão                                                                                                                                            |
| ----------------------------------- | ------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| `/chamados/`                        | `lista_chamados`    | lista paginada (5). Filtros: `?caixa=recebidos`, `?caixa=enviados` e `?status=NOVO` (e os outros status). Prazo vencido é destacado no template. |
| `/chamados/novo/`                   | `criar_chamado`     | abre o chamado, grava anexos, histórico, notificação e e-mail ao responsável                                                                     |
| `/chamados/<id>/`                   | `detalhes_chamado`  | ficha, mensagens, anexos, histórico e os formulários permitidos ao usuário                                                                       |
| `/chamados/<id>/aceitar/`           | `aceitar_chamado`   | responsável aceita o chamado; o status passa de Novo para Aberto                                                                                 |
| `/chamados/<id>/atualizar_chamado/` | `atualizar_chamado` | responsável muda o status e avisa o solicitante                                                                                                  |
| `/chamados/<id>/criar_mensagem/`    | `criar_mensagem`    | mensagem na conversa                                                                                                                             |
| `/chamados/<id>/criar_anexo/`       | `criar_anexo`       | anexo posterior à abertura                                                                                                                       |
| `/chamados/anexos/<id>/baixar/`     | `baixar_anexo`      | download autenticado                                                                                                                             |
| `/chamados/chamado/<id>/avaliar/`   | `avaliar_chamado`   | solicitante avalia chamado concluído ainda sem nota                                                                                              |
| `/chamados/servicos/`               | `lista_servicos`    | lista paginada (5), só empresa                                                                                                                   |
| `/chamados/servicos/novo/`          | `criar_servico`     | só empresa                                                                                                                                       |
| `/chamados/servicos/<pk>/editar/`   | `editar_servico`    | só empresa                                                                                                                                       |
| `/chamados/servicos/<pk>/excluir/`  | `excluir_servico`   | só empresa; bloqueia se houver chamado                                                                                                           |

`registrar` grava o histórico. `avisar` cria uma `Notificacao` para cada destinatário. `participantes` são o solicitante e o responsável, menos quem acabou de agir.

### Notificações (`apps/notificacoes/views.py`)

| Rota                                   | Nome                 | Visão                                       |
| -------------------------------------- | -------------------- | ------------------------------------------- |
| `/notificacoes/`                       | `lista_notificacoes` | lista paginada (5), só as do usuário logado |
| `/notificacoes/<id>/`                  | `abrir_notificacao`  | marca como lida e abre o chamado            |
| `/notificacoes/marcar-todas/`          | `marcar_todas_lidas` | POST marca todas                            |
| `/notificacoes/marcar-como-lida/<id>/` | `marcar_como_lida`   | POST marca uma sem abrir o chamado          |

`notificacoes_nao_lidas` é um context processor registrado em `setup/settings.py`. Ele coloca a quantidade de não lidas em todos os templates, para o contador do menu.

## E-mail

| Momento                                                                | Origem                                                            |
| ---------------------------------------------------------------------- | ----------------------------------------------------------------- |
| Empresa criada no admin, ou ação **Enviar/reenviar acesso por e-mail** | `apps/contas/emails.py` → `enviar_convite`                        |
| Funcionário criado ou convite reenviado                                | a mesma função                                                    |
| Chamado novo                                                           | `enviar_email_novo_chamado` em `apps/chamados/views.py`           |
| Esqueci minha senha                                                    | templates em `apps/contas/templates/contas/redefinicao-de-senha/` |

Em desenvolvimento, o envio usa o backend de console (`django.core.mail.backends.console.EmailBackend`) e a mensagem aparece no terminal do `runserver`. Em produção, o envio é feito por SMTP, pelas variáveis `EMAIL_*`.

## Admin

| Modelo                                                             | Onde                         |
| ------------------------------------------------------------------ | ---------------------------- |
| Empresa, Usuário, Setor                                            | `apps/contas/admin.py`       |
| Chamado (com mensagens, anexos e histórico na mesma tela), Serviço | `apps/chamados/admin.py`     |
| Notificação                                                        | `apps/notificacoes/admin.py` |

Salvar uma empresa **nova** cria o usuário e envia o convite. A ação em massa reenvia o acesso e ignora empresas que já finalizaram a conta. Máscaras de CNPJ e telefone no admin ficam em `static/js/admin_masks.js`.

Setores, serviços e funcionários são gerenciados nas telas da aplicação. O Django Admin reúne o cadastro das empresas e a consulta dos registros.

## Como baixar e rodar localmente

Requisito: Python 3.13.

Na pasta do projeto:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

No Linux ou no macOS, ative o ambiente com `source .venv/bin/activate`.

Crie um arquivo `.env` na raiz do projeto:

```env
DEBUG=True
SECRET_KEY=uma-chave-longa-e-aleatoria
```

Com `DEBUG=True`, o Django serve os anexos em `/media/` e registra no terminal o link de convite. Sem `DATABASE_URL`, o banco local é o arquivo `db.sqlite3`.

```powershell
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Abra [http://127.0.0.1:8000/login/](http://127.0.0.1:8000/login/). O superusuário é administrador: o login da aplicação manda para [http://127.0.0.1:8000/admin/](http://127.0.0.1:8000/admin/).

### Primeiro uso, do zero

1. No admin, cadastre uma **Empresa**, com CNPJ e telefone no formato do formulário.
2. Copie o link `>>> Link para finalizar a conta` que apareceu no terminal.
3. Defina a senha da empresa e entre com o e-mail dela.
4. Em **Setores**, crie pelo menos um setor.
5. Em **Serviços**, crie pelo menos um serviço nesse setor.
6. Em **Funcionários**, cadastre alguém, finalize a conta pelo link do terminal e entre com esse usuário.
7. Com qualquer uma das duas contas, abra um chamado em **Chamados**. O responsável precisa ser um funcionário que já finalizou a conta.

### Variáveis de ambiente

O arquivo `setup/settings.py` lê essas variáveis com `python-dotenv`. Para executar o projeto na máquina local, defina `DEBUG` e `SECRET_KEY`.

| Variável                                                                              | Padrão                                      | Para que serve                                             |
| ------------------------------------------------------------------------------------- | ------------------------------------------- | ---------------------------------------------------------- |
| `DEBUG`                                                                               | `False`                                     | `True` no desenvolvimento                                  |
| `SECRET_KEY`                                                                          | definida no `.env`                          | chave do Django para sessões e tokens                      |
| `DATABASE_URL`                                                                        | vazio (SQLite)                              | URL do PostgreSQL; se existir, o SQLite é ignorado         |
| `ALLOWED_HOSTS`                                                                       | `localhost`, `127.0.0.1` e o host do Render | hosts aceitos                                              |
| `CSRF_TRUSTED_ORIGINS`                                                                | vazio                                       | origens HTTPS do deploy, separadas por vírgula             |
| `EMAIL_BACKEND`                                                                       | console                                     | em produção, `django.core.mail.backends.smtp.EmailBackend` |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS` | localhost / 587 / TLS ligado                | SMTP                                                       |
| `DEFAULT_FROM_EMAIL`                                                                  | `Hermes Desk <nao-responda@hermesdesk.com>` | remetente                                                  |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`                                            | vazios                                      | habilitam o login com Google                              |
| `USE_SUPABASE_STORAGE`                                                                | `False`                                     | `True` envia anexos ao Supabase                            |
| `SUPABASE_URL`, `SUPABASE_SECRET_KEY`, `SUPABASE_BUCKET`                              | bucket `anexos`                             | credenciais do storage                                     |

Fuso e idioma já vêm definidos: `pt-br` e `America/Recife`.

## Stack

- Django 6.1 e django-allauth (conta por e-mail e Google)
- SQLite local ou PostgreSQL (`psycopg` + `dj-database-url`)
- WhiteNoise e Gunicorn
- Supabase Storage para anexos em produção
- Tailwind CSS via CDN nos templates
