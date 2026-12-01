# Hermes Desk — Roadmap / Checklist (MVP utilizável)

Ordem sugerida: cada fase depende da anterior. Marque `[x]` ao concluir.

---

## Fase 0 — Bugs que quebram o uso hoje

- [x] Corrigir download de anexo (`baixar_anexo` — queryset inválido `Chamado(request.user)`)
- [x] Corrigir crash ao enviar mensagem/anexo sem responsável (`responsavel.nome` → usar `request.user.nome`)
- [x] Impedir abertura de chamado se o usuário não tiver empresa (reativar checagem)
- [x] Exibir `django.contrib.messages` no `base.html` (sucesso/erro nas telas internas)
- [ ] Corrigir tipagem visual de mensagens no login (sucesso ≠ erro vermelho)
- [x] Corrigir `search_fields` do `NotificacaoAdmin` (`usuario__email`, `usuario__nome`)
- [x] Corrigir link "Voltar" em criar usuário/empresa (apontar para início ou listagem)

---

## Fase 1 — Isolamento por empresa e permissões

- [ ] Criar helper/queryset único de chamados visíveis por usuário (empresa + papel)
- [ ] Filtrar `lista_chamados` por empresa (ADMIN global vê tudo; demais só a própria)
- [ ] Filtrar atendentes notificados na abertura **só da mesma empresa**
- [ ] Restringir `StatusChamadoForm.responsavel` a atendentes da **mesma empresa** + setor
- [ ] Proteger `detalhes_chamado` (só quem tem direito vê o chamado)
- [ ] Proteger `atualizar_chamado`, `criar_mensagem`, `criar_anexo`, `baixar_anexo` (anti-IDOR)
- [ ] Impedir CLIENTE de alterar status/prioridade/responsável (só ADMIN / responsável / atendente autorizado)
- [ ] Definir e documentar regra matriz × filial (matriz vê filiais? filiais isoladas?)
- [ ] Aplicar a regra matriz/filial no helper de escopo

### Papéis

- [ ] Separar papéis na prática: Admin plataforma × Admin empresa × Atendente × Funcionário
- [ ] (Opcional model) novo tipo `ADMIN_EMPRESA` **ou** regra: `ADMIN` com `empresa` preenchida = admin da empresa
- [ ] Garantir que Admin plataforma possa ficar sem empresa; demais usuários **obrigatoriamente** com empresa
- [ ] Ao criar `tipo=ADMIN` pela UI, definir `is_staff` se for admin de plataforma

---

## Fase 2 — Gestão de empresas (admin plataforma)

- [ ] Listagem de empresas (nome, CNPJ, tipo, matriz, data)
- [ ] Busca/filtro na listagem
- [ ] Edição de empresa
- [ ] Ativar/desativar empresa (campo `ativa` ou uso de flag equivalente)
- [ ] Validar: filial exige matriz; matriz não aponta para si mesma
- [ ] Mensagem de sucesso após criar/editar
- [ ] Fluxo pós-cadastro: criar o primeiro admin da empresa logo após cadastrá-la

---

## Fase 3 — Gestão de usuários (dentro da empresa)

- [ ] Listagem de usuários com filtro (empresa, tipo, setor, ativo)
- [ ] Edição de usuário (nome, telefone, setor, tipo, empresa)
- [ ] Ativar/desativar usuário (`is_active`)
- [ ] Admin da empresa só gerencia usuários da **própria** empresa
- [ ] Senha no formulário com confirmação + `AUTH_PASSWORD_VALIDATORS`
- [ ] Tela/ação de redefinir senha (pelo admin)
- [ ] “Esqueci minha senha” (e-mail ou fluxo mínimo aceitável)
- [ ] Edição do próprio perfil (nome, telefone, senha)
- [ ] Bloquear login de usuário inativo e/ou empresa inativa

---

## Fase 4 — Autenticação e navegação básica

- [ ] Respeitar `?next=` no login após `@login_required`
- [ ] Feedback claro de login/logout
- [ ] (Opcional) forçar troca de senha no primeiro acesso
- [ ] Páginas 403/404 amigáveis

---

## Fase 5 — Ciclo de vida do chamado (operação diária)

### Abertura

- [ ] Campo **em cópia** no formulário de abertura
- [ ] Permitir anexo já na abertura do chamado
- [ ] Exibir protocolo/número do chamado de forma clara após abrir

### Fila / listagem

- [ ] Filtros: status, prioridade, setor, responsável, prazo, busca (título/ID)
- [ ] Ordenação padrão (ex.: mais recentes / prioridade)
- [ ] Paginação
- [ ] Destaque visual de prazo vencido / próximo do vencimento
- [ ] Incluir na lista do cliente os chamados em que ele está **em cópia**

### Atendimento

- [ ] Botão **“Assumir chamado”** (atendente do setor/empresa)
- [ ] Só ADMIN / responsável / atendente autorizado alteram status, prioridade e responsável
- [ ] Regras de transição de status (ex.: Aberto → Em andamento → Fechado → Arquivado)
- [ ] Registrar data de fechamento (e, se possível, texto de solução)
- [ ] Restringir mensagens/anexos em `FECHADO` (hoje só bloqueia `ARQUIVADO`)
- [ ] Reabertura controlada (quem pode e quando)
- [ ] Exibir responsável, datas de abertura/atualização e horário das mensagens nos detalhes

### Em cópia e histórico

- [ ] Selecionar/editar em cópia na UI
- [ ] Notificar em cópia na abertura (não só em nova mensagem)
- [ ] Histórico sempre com o nome de quem realmente fez a ação

### Anexos

- [ ] Validar tamanho máximo e extensões permitidas
- [ ] Garantir permissão no download (já coberto na Fase 1; validar de ponta a ponta)
- [ ] (Se Supabase) implementar `delete()` no storage quando remover anexo

---

## Fase 6 — Notificações utilizáveis

- [ ] Cada notificação com link direto para o chamado
- [ ] Badge de não lidas no menu lateral
- [ ] Ação “Marcar todas como lidas”
- [ ] Mostrar data/hora na listagem de notificações
- [ ] Estilizar tela de notificações no padrão do sistema
- [ ] Não notificar usuários de outras empresas

---

## Fase 7 — Dashboard operacional

- [ ] Contadores na home: abertos, em andamento, atrasados, fechados (escopo do papel/empresa)
- [ ] Atalhos corretos por papel (cliente → meus chamados; atendente → fila do setor; admin → gestão)
- [ ] (Opcional) listagem rápida dos N chamados mais urgentes/atrasados

---

## Fase 8 — E-mail (MVP sólido)

- [ ] Configurar `EMAIL_BACKEND` de verdade (remover `MAILERS` inválido)
- [ ] E-mail: chamado aberto / atribuído
- [ ] E-mail: nova mensagem no chamado
- [ ] E-mail: mudança de status
- [ ] E-mail: recuperação de senha
- [ ] Templates de e-mail simples em português

---

## Fase 9 — Segurança e deploy

- [ ] `SECRET_KEY` lida de variável de ambiente (parar de hardcodar)
- [ ] `.env` e `db.sqlite3` no `.gitignore` (e remover do versionamento se já entraram)
- [ ] Usar `dj_database_url` (ou corrigir parser para respeitar porta da URL)
- [ ] WhiteNoise/`STORAGES` de staticfiles independente do flag do Supabase
- [ ] Headers/cookies seguros com `DEBUG=False` (`SECURE_SSL_REDIRECT`, `SESSION_COOKIE_SECURE`, etc., conforme host)
- [ ] Revisar `ALLOWED_HOSTS` / `CSRF_TRUSTED_ORIGINS` de produção

---

## Fase 10 — Qualidade e operação

- [ ] Testes: permissões e isolamento entre empresas
- [ ] Testes: abertura → mensagem → anexo → atualização de status
- [ ] Testes: download de anexo autorizado vs negado
- [ ] Ajustar `popular_database` (deps no `requirements`, idempotência, criar 1 ADMIN + papéis por empresa)
- [ ] Documentar no README: como subir local, criar superuser, variáveis de ambiente, papéis

---

## Ordem resumida (visão rápida)

1. Fase 0 — Bugs críticos  
2. Fase 1 — Multi-empresa + permissões  
3. Fase 2 — CRUD empresas  
4. Fase 3 — CRUD usuários  
5. Fase 4 — Auth/navegação  
6. Fase 5 — Chamados operacionais  
7. Fase 6 — Notificações  
8. Fase 7 — Dashboard  
9. Fase 8 — E-mail  
10. Fase 9 — Segurança/deploy  
11. Fase 10 — Testes/docs  

**MVP “dá para usar na empresa”:** Fases 0 → 6 concluídas.  
**MVP “pronto para demonstrar/produção acadêmica com mais solidez”:** até Fase 9–10.
