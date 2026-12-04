# Hermes Desk — Roadmap / Checklist

## Como o sistema funciona

1. **Django Admin (nós)** — cadastramos as empresas em `/admin/`. Ao salvar, o sistema cria a conta de acesso
   da empresa (login = e-mail da empresa) e envia um e-mail "Finalize sua conta" com link para definir a senha.
2. **Empresa** — entra no sistema, cadastra os **funcionários** (nome, e-mail, setor). Cada funcionário recebe o
   e-mail "Finalize sua conta". A empresa vê todos os chamados dela e também pode abrir chamados.
3. **Funcionário** — finaliza a conta pelo link, abre chamados e atende os chamados que recebe
   (mensagens, anexos e atualização de status).

Tipos de usuário: `ADMIN` (Django Admin), `EMPRESA` e `FUNCIONARIO`. Não existem mais matriz/filial, cliente e atendente.

### Abertura de chamado

1. **Destino** — setor → funcionário daquele setor → tipo de serviço (lista de serviços por setor em
   `SERVICOS_POR_SETOR`, em `apps/chamados/models.py`).
2. **Detalhes** — título, tipo (solicitação, dúvida, acesso, melhoria, problema, outro), prioridade
   (baixa, média, alta), detalhes, anexos e prazo.

Só o funcionário que recebeu o chamado altera o status. Solicitante e funcionário trocam mensagens e anexos.

---

## Feito

- [x] Cadastro de empresa no Django Admin com envio automático do acesso por e-mail
- [x] Ação no admin "Enviar/reenviar acesso por e-mail"
- [x] Link "Finalize sua conta" (token do Django, vale 3 dias e só uma vez)
- [x] Empresa: listar, cadastrar, editar, desativar funcionários e reenviar convite
- [x] Empresa desativada no admin não consegue fazer login
- [x] Abertura de chamado em 2 etapas (Destino e Detalhes), com anexos na abertura
- [x] Validação: funcionário e serviço precisam ser do setor escolhido e da mesma empresa
- [x] Isolamento: cada usuário só vê/baixa anexos dos chamados que pode ver
- [x] Lista de chamados com filtros (recebidos / abertos por mim / status) e destaque de prazo vencido
- [x] Detalhes do chamado: mensagens, anexos, histórico e atualização de status (só o responsável)
- [x] Notificações: link direto para o chamado, contador no menu e "marcar todas como lidas"
- [x] E-mail ao funcionário quando recebe um chamado novo
- [x] Painel inicial com contadores (abertos, em andamento, concluídos, recebidos)
- [x] `popular_database` adaptado ao novo modelo

## Próximos passos (opcionais)

- [ ] Configurar SMTP de verdade no Render (variáveis `EMAIL_*` no `settings.py`)
- [ ] "Esqueci minha senha" (dá para reaproveitar o mesmo link de finalizar conta)
- [ ] Edição do próprio perfil (nome, telefone, senha)
- [ ] Paginação na lista de chamados
- [ ] Validar tamanho máximo e extensões de anexos
- [ ] Páginas 403/404 personalizadas
- [ ] README com instruções para rodar o projeto

---

## Rodando localmente

```bash
python manage.py migrate
python manage.py createsuperuser        # nossa conta do Django Admin
python manage.py runserver
```

Sem SMTP configurado, os e-mails (com o link "Finalize sua conta") aparecem no terminal do `runserver`.
Para dados de teste: `pip install faker` e `python manage.py popular_database` (senha de todos: `senha123`).
