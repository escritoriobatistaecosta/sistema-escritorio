-- Batista & Costa Advocacia: banco de dados para o Supabase
-- Cole TUDO no SQL Editor de um projeto NOVO e clique em Run (uma única vez).

-- ===================== USUÁRIOS E PERFIS =====================
create table public.perfis (
  id uuid primary key references auth.users(id) on delete cascade,
  nome text not null default '',
  perfil text not null default 'consulta' check (perfil in
    ('administrador','advogado','financeiro','atendimento','estagiario','correspondente','consulta')),
  ativo boolean not null default false
);

create function public.meu_perfil() returns text
language sql stable security definer set search_path = '' as
$$ select perfil from public.perfis where id = auth.uid() and ativo $$;

create function public.tem_perfil(lista text) returns boolean
language sql stable set search_path = '' as
$$ select coalesce(public.meu_perfil() = any(string_to_array(lista, ',')), false) $$;

create function public.novo_usuario() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  insert into public.perfis (id, nome) values (new.id, coalesce(new.email, ''));
  return new;
end $$;
create trigger ao_criar_usuario after insert on auth.users
for each row execute function public.novo_usuario();

-- ===================== PESSOAS =====================
create table public.pessoas (
  id bigint generated always as identity primary key,
  tipo text not null default 'Pessoa física',
  nome text not null check (trim(nome) <> ''),
  nome_social text, nome_fantasia text, cpf_cnpj text,
  rg text, orgao_expedidor text, data_nascimento date, estado_civil text,
  profissao text, nacionalidade text,
  representante_nome text, representante_documento text, inscricao text,
  endereco text, numero text, complemento text, bairro text, cidade text,
  estado text, cep text, pais text,
  telefone text, telefone2 text, whatsapp text, email text, email2 text,
  melhor_horario text, forma_contato text[] not null default '{}',
  como_conheceu text, indicado_por text,
  prioritario boolean not null default false, acessibilidade text,
  conflito_interesses text, autoriza_dados boolean not null default false,
  fonte_informacao text, confirmacao text, observacoes text,
  arquivado boolean not null default false,
  criado_em timestamptz not null default now(),
  criado_por uuid default auth.uid() references public.perfis(id)
);
create unique index pessoas_documento on public.pessoas
  ((regexp_replace(upper(cpf_cnpj), '[^0-9A-Z]', '', 'g')))
  where regexp_replace(upper(cpf_cnpj), '[^0-9A-Z]', '', 'g') <> '';

-- ===================== ATENDIMENTOS =====================
create table public.atendimentos (
  id bigint generated always as identity primary key,
  data_hora timestamptz not null default now(),
  forma text, atendente text,
  advogado_id uuid references public.perfis(id),
  status text not null default 'Inicial',
  prioridade text not null default 'Normal',
  origem text, data_retorno date, resumo text,
  areas text[] not null default '{}', area_outra text,
  procedimentos text[] not null default '{}', procedimento_outro text,
  procedimento_confirmado boolean not null default false,
  relato text, objetivo text, pedidos text,
  existe_prazo text, risco_direito text, tentativa_solucao text, acordos_anteriores text,
  testemunhas text, preservar text, desejo text[] not null default '{}',
  entregas_por text,
  triagem text[] not null default '{}', orientacao text, proximo_responsavel text, proximo_passo date,
  motivos_encerramento text[] not null default '{}', detalhe_encerramento text,
  data_encerramento date, encerrado_por text,
  cliente_comunicado boolean not null default false, comunicacao_data date, comunicacao_forma text,
  encaminhado boolean not null default false, encaminhado_para text, encaminhado_contato text,
  documentos_devolvidos text, observacoes_finais text,
  classificacao text,
  declaracao_status text[] not null default '{}', declaracao_motivo text,
  declaracao_solicitada_em date, declaracao_entregue_em date, declaracao_assinada_em date,
  declaracao_recebida_em date, declaracao_local text, declaracao_conferida_por text,
  declaracao_observacao text,
  sigilo text not null default 'Normal' check (sigilo in ('Normal','Restrito')),
  arquivado boolean not null default false,
  criado_em timestamptz not null default now(),
  criado_por uuid default auth.uid() references public.perfis(id)
);

-- ===================== CASOS (demandas e processos) =====================
create table public.casos (
  id bigint generated always as identity primary key,
  titulo text not null check (trim(titulo) <> ''),
  atendimento_id bigint references public.atendimentos(id),
  area text, medida text, foro text, valor_causa numeric(14,2),
  prioridade text not null default 'Normal',
  responsavel_id uuid references public.perfis(id),
  substituto_id uuid references public.perfis(id),
  revisor_id uuid references public.perfis(id),
  etapa text not null default 'Em elaboração',
  preparacao text[] not null default '{}',
  solicitado_em date, aceito_em date, prazo_informado text, data_limite timestamptz,
  providencia text, pendencia_protocolo text, data_prevista date,
  conferencia_final_por text, motivo_atraso text, comunicacao_cliente text,
  numero_processo text, data_protocolo date, hora_protocolo time,
  tribunal text, comarca text, vara text, classe text, assunto text,
  segredo_justica boolean not null default false,
  justica_gratuita text default 'Não', meio_processo text, link_consulta text,
  protocolado_por uuid references public.perfis(id),
  motivo_transferencia text,
  declaracao_status text[] not null default '{}',
  observacoes text,
  sigilo text not null default 'Normal' check (sigilo in ('Normal','Restrito')),
  arquivado boolean not null default false,
  criado_em timestamptz not null default now(),
  criado_por uuid default auth.uid() references public.perfis(id),
  constraint protocolo_completo check ((coalesce(numero_processo,'') = '') = (data_protocolo is null))
);

create table public.vinculos (
  id bigint generated always as identity primary key,
  pessoa_id bigint not null references public.pessoas(id),
  caso_id bigint references public.casos(id),
  atendimento_id bigint references public.atendimentos(id),
  lado text not null check (lado in ('Cliente','Parte contrária')),
  papel text,
  arquivado boolean not null default false,
  check (caso_id is not null or atendimento_id is not null)
);

-- ===================== DOCUMENTOS =====================
create table public.documentos (
  id bigint generated always as identity primary key,
  caso_id bigint references public.casos(id),
  atendimento_id bigint references public.atendimentos(id),
  descricao text not null check (trim(descricao) <> ''),
  situacao text not null default 'Faltante' check (situacao in ('Faltante','Entregue','Devolvido','Dispensado')),
  obrigatorio boolean not null default true,
  sigilo text not null default 'Normal' check (sigilo in ('Normal','Restrito')),
  motivo text, responsavel_providenciar text, pedido_em date, prazo_entrega date, consequencia text,
  entregue_em date, entregue_por text, meio_entrega text, tipo_arquivo text, quantidade int,
  formato text, legivel boolean not null default false, conferido boolean not null default false,
  conferido_por text, recebido_por text, local_armazenamento text, devolvido_em date, observacoes text,
  arquivado boolean not null default false,
  criado_em timestamptz not null default now(),
  check (caso_id is not null or atendimento_id is not null)
);

-- ===================== PRAZOS, MOVIMENTAÇÕES E COMPROMISSOS =====================
create table public.prazos (
  id bigint generated always as identity primary key,
  caso_id bigint references public.casos(id),
  atendimento_id bigint references public.atendimentos(id),
  tipo text not null default 'Prazo' check (tipo in ('Prazo','Movimentação','Audiência','Reunião','Tarefa')),
  descricao text not null check (trim(descricao) <> ''),
  data_publicacao date, data_ciencia date, orgao text, prazo_iniciado date,
  data_final date, hora time, local_link text,
  responsavel_id uuid references public.perfis(id),
  status text not null default 'Pendente' check (status in ('Pendente','Concluído','Cancelado')),
  providencia text, concluido_em date, documento_produzido text,
  revisao text, comunicacao_cliente text,
  participantes text, documentos_necessarios text, testemunhas text, orientacoes text, resultado text,
  criado_em timestamptz not null default now(),
  constraint data_obrigatoria check (tipo = 'Movimentação' or data_final is not null)
);

create table public.comunicacoes (
  id bigint generated always as identity primary key,
  pessoa_id bigint not null references public.pessoas(id),
  caso_id bigint references public.casos(id),
  atendimento_id bigint references public.atendimentos(id),
  data_hora timestamptz not null default now(),
  meio text, contato_por text, pessoa_contatada text, assunto text, resumo text,
  documento text, prazo_informado text,
  confirmou_recebimento boolean not null default false,
  proxima_acao text,
  arquivado boolean not null default false
);

-- ===================== FINANCEIRO =====================
create table public.contratos (
  id bigint generated always as identity primary key,
  caso_id bigint not null references public.casos(id),
  numero text,
  situacao text not null default 'Não assinado',
  modalidade text not null default 'Somente valor fixo à vista',
  motivo_alteracao text,
  objeto text, advogado_responsavel text, forma_assinatura text, testemunhas text,
  data_assinatura date, data_inicio date, data_fim date, condicao_encerramento text,
  servicos_incluidos text, servicos_excluidos text, regras_rescisao text,
  regras_despesas text, regras_contas text, local_arquivo text,
  valor_fixo numeric(14,2) not null default 0 check (valor_fixo >= 0),
  entrada numeric(14,2) not null default 0 check (entrada >= 0),
  correcao text, multa text, juros text, desconto numeric(14,2), condicao_desconto text,
  percentual numeric(5,2) not null default 0 check (percentual between 0 and 100),
  base_calculo text, incide_sobre text, momento_vencimento text, condicao_exito text,
  incide_futuras boolean not null default false, incide_acordo boolean not null default false,
  incide_juros boolean not null default false, incide_sucumbencia boolean not null default false,
  comprovacao text, valor_base_estimado numeric(14,2), valor_base_recebido numeric(14,2),
  formas_pagamento text[] not null default '{}', periodicidade text, dia_vencimento int,
  carencia text, data_renegociacao date, nova_condicao text,
  ultima_cobranca date, forma_cobranca text, situacao_financeira text not null default 'Regular',
  negociacao text, observacoes text,
  criado_em timestamptz not null default now()
);

create table public.parcelas (
  id bigint generated always as identity primary key,
  contrato_id bigint not null references public.contratos(id),
  numero int not null default 1,
  tipo text not null default 'Parcela' check (tipo in ('Entrada','Parcela','Percentual de êxito','Mensalidade','Consulta','Outro')),
  referencia text,
  vencimento date not null,
  valor numeric(14,2) not null check (valor > 0),
  situacao text not null default 'Ativa' check (situacao in ('Ativa','Cancelada','Renegociada','Devolvida')),
  observacoes text
);

create table public.pagamentos (
  id bigint generated always as identity primary key,
  parcela_id bigint not null references public.parcelas(id),
  data_hora timestamptz not null default now(),
  valor numeric(14,2) not null check (valor > 0),
  acrescimos numeric(14,2) not null default 0 check (acrescimos >= 0),
  desconto numeric(14,2) not null default 0 check (desconto >= 0),
  forma text, pagador text, banco text, agencia_conta text, chave_pix text, transacao text,
  recebido_por text, conferido_por text,
  estornado boolean not null default false,
  observacoes text,
  registrado_por uuid default auth.uid() references public.perfis(id),
  criado_em timestamptz not null default now()
);

create table public.despesas (
  id bigint generated always as identity primary key,
  caso_id bigint not null references public.casos(id),
  natureza text not null default 'Despesa' check (natureza in ('Despesa','Adiantamento do cliente')),
  tipo text, descricao text not null check (trim(descricao) <> ''),
  valor numeric(14,2) not null check (valor > 0),
  data date not null default current_date,
  quem_pagou text, pago_por text default 'Escritório' check (pago_por in ('Escritório','Cliente')),
  reembolsavel boolean not null default false,
  reembolso_pedido_em date, reembolsado_em date,
  abate_honorarios boolean not null default false,
  usa_em_despesas boolean not null default true,
  exige_contas boolean not null default true,
  prestado_contas boolean not null default false,
  forma_devolucao text,
  cancelada boolean not null default false
);

-- ===================== ANEXOS =====================
create table public.anexos (
  id bigint generated always as identity primary key,
  entidade text not null check (entidade in
    ('pessoas','atendimentos','casos','documentos','prazos','comunicacoes','contratos','pagamentos','despesas')),
  registro_id bigint not null,
  categoria text not null default 'Outro',
  nome text not null,
  caminho text not null unique,
  sigilo text not null default 'Normal' check (sigilo in ('Normal','Restrito')),
  arquivado boolean not null default false,
  criado_em timestamptz not null default now(),
  criado_por uuid default auth.uid() references public.perfis(id)
);

-- ===================== HISTÓRICO E TRANSFERÊNCIAS =====================
create table public.historico (
  id bigint generated always as identity primary key,
  quando timestamptz not null default now(),
  usuario uuid,
  tabela text not null, registro text not null, acao text not null,
  antes jsonb, depois jsonb
);

create table public.transferencias (
  id bigint generated always as identity primary key,
  caso_id bigint not null references public.casos(id),
  de text, para text not null, motivo text,
  usuario uuid default auth.uid(),
  quando timestamptz not null default now()
);

create function public.registrar_historico() returns trigger
language plpgsql security definer set search_path = '' as $$
declare a jsonb; d jsonb;
begin
  if tg_op <> 'INSERT' then a := to_jsonb(old); end if;
  if tg_op <> 'DELETE' then d := to_jsonb(new); end if;
  insert into public.historico (usuario, tabela, registro, acao, antes, depois)
  values (auth.uid(), tg_table_name, coalesce(d, a)->>'id',
          case tg_op when 'INSERT' then 'Criou' when 'UPDATE' then 'Alterou' else 'Excluiu' end, a, d);
  return coalesce(new, old);
end $$;

-- o app chama esta função quando alguém abre um registro, uma lista ou baixa um arquivo
create function public.registrar_acesso(p_tabela text, p_registro text) returns void
language sql security definer set search_path = '' as $$
  insert into public.historico (usuario, tabela, registro, acao)
  select auth.uid(), p_tabela, p_registro, 'Visualizou' where public.meu_perfil() is not null
$$;

-- ===================== TRAVAS DO MANUAL =====================
create function public.travas_atendimento() returns trigger
language plpgsql set search_path = '' as $$
begin
  if new.status in ('Encerrado','Não contratado','Convertido em contrato')
     and (tg_op = 'INSERT' or new.status is distinct from old.status) then
    if coalesce(new.classificacao,'') = '' then
      raise exception 'TRAVA: escolha a classificação (e a pendência) antes de concluir o atendimento.';
    end if;
    if new.status <> 'Convertido em contrato' and cardinality(new.motivos_encerramento) = 0 then
      raise exception 'TRAVA: marque o motivo do encerramento.';
    end if;
  end if;
  return new;
end $$;
create trigger travas before insert or update on public.atendimentos
for each row execute function public.travas_atendimento();

-- security definer: a trava enxerga também documentos restritos
create function public.travas_caso() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  if 'Pronto para protocolo' = any(new.preparacao)
     and (tg_op = 'INSERT' or not 'Pronto para protocolo' = any(old.preparacao))
     and exists (select 1 from public.documentos d where not d.arquivado and d.obrigatorio
                 and (d.caso_id = new.id or d.atendimento_id = new.atendimento_id)
                 and d.situacao <> 'Dispensado' and (d.situacao <> 'Entregue' or not d.conferido)) then
    raise exception 'TRAVA: há documento obrigatório não entregue ou não conferido.';
  end if;
  if coalesce(new.numero_processo,'') <> '' then
    if coalesce(new.tribunal,'') = '' then
      raise exception 'TRAVA: informe o tribunal ou órgão do protocolo.';
    end if;
    -- processo antigo entra direto; demanda que passa a protocolada precisa do comprovante
    if tg_op = 'UPDATE' and coalesce(old.numero_processo,'') = '' and not exists
       (select 1 from public.anexos x where x.entidade = 'casos' and x.registro_id = new.id
          and x.categoria = 'Comprovante de protocolo' and not x.arquivado) then
      raise exception 'TRAVA: anexe o comprovante de protocolo (tela Anexos) antes de informar o número.';
    end if;
  end if;
  return new;
end $$;
create trigger travas before insert or update on public.casos
for each row execute function public.travas_caso();

create function public.registrar_transferencia() returns trigger
language plpgsql security definer set search_path = '' as $$
declare antes text; depois text;
begin
  depois := case when coalesce(new.numero_processo,'') = '' then 'Não protocolados' else 'Protocolados' end;
  if tg_op = 'UPDATE' then
    antes := case when coalesce(old.numero_processo,'') = '' then 'Não protocolados' else 'Protocolados' end;
  end if;
  if antes is distinct from depois then
    insert into public.transferencias (caso_id, de, para, motivo)
    values (new.id, antes, depois,
            coalesce(new.motivo_transferencia, case when antes is null then 'Cadastro' else 'Protocolo realizado' end));
  end if;
  return new;
end $$;
create trigger transferencia after insert or update on public.casos
for each row execute function public.registrar_transferencia();

create function public.travas_contrato() returns trigger
language plpgsql set search_path = '' as $$
begin
  if new.modalidade is distinct from old.modalidade and
     (coalesce(new.motivo_alteracao,'') = '' or new.motivo_alteracao is not distinct from old.motivo_alteracao) then
    raise exception 'TRAVA: para mudar a modalidade, escreva um novo motivo da alteração.';
  end if;
  return new;
end $$;
create trigger travas before update on public.contratos
for each row execute function public.travas_contrato();

-- ===================== SEGURANÇA (RLS) =====================
-- o que estiver ligado a um atendimento restrito herda o sigilo
create function public.atendimento_liberado(p_id bigint) returns boolean
language sql stable security definer set search_path = '' as $$
  select p_id is null or public.tem_perfil('administrador,advogado')
         or exists (select 1 from public.atendimentos where id = p_id and sigilo = 'Normal')
$$;
revoke execute on function public.atendimento_liberado(bigint) from public, anon;
grant execute on function public.atendimento_liberado(bigint) to authenticated, service_role;
revoke all on all tables in schema public from anon, authenticated;

do $$
declare
  t record; cond_ler text; cond_gravar text; extra text;
  todos constant text := 'administrador,advogado,financeiro,atendimento,estagiario';
  operacao constant text := 'administrador,advogado,atendimento,estagiario';
  dinheiro constant text := 'administrador,advogado,financeiro';
  -- quem não é advogado/administrador não vê o que é Restrito
  sigilo constant text := '(sigilo = ''Normal'' or public.tem_perfil(''administrador,advogado''))';
  -- registro ligado a caso ou atendimento só aparece para quem enxerga o "pai" (herda o sigilo)
  da_ficha constant text := ' and public.atendimento_liberado(atendimento_id)';
  do_caso constant text := '(caso_id is null or exists (select 1 from public.casos k where k.id = caso_id))';
begin
  for t in select * from (values
    -- tabela, quem lê, quem grava, restrição adicional
    ('pessoas',        todos,    operacao, 'true'),
    ('atendimentos',   operacao, operacao, sigilo),
    ('casos',          todos,    operacao, sigilo),
    ('vinculos',       todos,    operacao, do_caso || da_ficha),
    ('documentos',     operacao, operacao, sigilo || ' and ' || do_caso || da_ficha),
    ('prazos',         todos,    operacao, do_caso || da_ficha),
    ('comunicacoes',   operacao, operacao, do_caso || da_ficha),
    ('contratos',      dinheiro, dinheiro, do_caso),
    ('parcelas',       dinheiro, dinheiro, 'exists (select 1 from public.contratos c where c.id = contrato_id)'),
    ('pagamentos',     dinheiro, dinheiro, 'exists (select 1 from public.parcelas p where p.id = parcela_id)'),
    ('despesas',       dinheiro, dinheiro, do_caso),
    ('transferencias', todos,    '',       do_caso)
  ) as r(tabela, leitura, escrita, extra)
  loop
    cond_ler := format('public.tem_perfil(%L) and %s', t.leitura, t.extra);
    cond_gravar := format('public.tem_perfil(%L) and %s', t.escrita, t.extra);
    execute format('alter table public.%I enable row level security', t.tabela);
    execute format('grant select on public.%I to authenticated', t.tabela);
    execute format('create policy ler on public.%I for select to authenticated using (%s)', t.tabela, cond_ler);
    if t.escrita <> '' then
      -- ninguém exclui: arquiva, cancela ou estorna
      execute format('grant insert, update on public.%I to authenticated', t.tabela);
      execute format('create policy incluir on public.%I for insert to authenticated with check (%s)', t.tabela, cond_gravar);
      execute format('create policy alterar on public.%I for update to authenticated using (%s) with check (%s)',
                     t.tabela, cond_gravar, cond_gravar);
      execute format('create trigger historico after insert or update or delete on public.%I
                      for each row execute function public.registrar_historico()', t.tabela);
    end if;
  end loop;
end $$;

-- consulta limitada: só lê casos, prazos e pessoas não restritos
create policy consulta_casos on public.casos for select to authenticated
  using (public.tem_perfil('consulta') and sigilo = 'Normal');
create policy consulta_prazos on public.prazos for select to authenticated
  using (public.tem_perfil('consulta') and (caso_id is null or exists (select 1 from public.casos k where k.id = caso_id)));
-- correspondente: só os casos em que é responsável, substituto ou revisor, e os prazos deles
create policy correspondente_casos on public.casos for select to authenticated
  using (public.tem_perfil('correspondente') and auth.uid() in (responsavel_id, substituto_id, revisor_id));
create policy correspondente_prazos on public.prazos for select to authenticated
  using (public.tem_perfil('correspondente') and exists (select 1 from public.casos k where k.id = caso_id));

-- anexo só aparece para quem enxerga o registro a que ele pertence
create function public.ve_registro(entidade text, registro bigint) returns boolean
language plpgsql stable set search_path = '' as $$
declare achou boolean;
begin
  execute format('select exists (select 1 from public.%I where id = $1)', entidade) into achou using registro;
  return achou;
end $$;

alter table public.anexos enable row level security;
grant select, insert, update on public.anexos to authenticated;
create policy acesso on public.anexos for all to authenticated
  using (public.ve_registro(entidade, registro_id)
         and (sigilo = 'Normal' or public.tem_perfil('administrador,advogado')))
  with check (public.tem_perfil('administrador,advogado,financeiro,atendimento,estagiario')
         and public.ve_registro(entidade, registro_id)
         and (sigilo = 'Normal' or public.tem_perfil('administrador,advogado')));
create trigger historico after insert or update or delete on public.anexos
for each row execute function public.registrar_historico();

alter table public.perfis enable row level security;
grant select, update on public.perfis to authenticated;
create policy ler on public.perfis for select to authenticated
  using (id = auth.uid() or public.meu_perfil() is not null);
create policy alterar on public.perfis for update to authenticated
  using (public.tem_perfil('administrador')) with check (public.tem_perfil('administrador'));
create trigger historico after update on public.perfis
for each row execute function public.registrar_historico();

alter table public.historico enable row level security;
grant select on public.historico to authenticated;
create policy ler on public.historico for select to authenticated using (public.tem_perfil('administrador'));

grant select, insert, update on all tables in schema public to service_role;

-- ===================== VISÕES =====================
create view public.v_parcelas with (security_invoker = true) as
select p.id, p.contrato_id, c.caso_id, k.titulo as caso, p.numero, p.tipo, p.referencia,
       p.vencimento, p.valor, coalesce(g.recebido, 0) as pago,
       case when p.situacao <> 'Ativa' then 0 else greatest(p.valor - coalesce(g.quitado, 0), 0) end as saldo,
       case when p.situacao <> 'Ativa' then p.situacao
            when coalesce(g.quitado, 0) >= p.valor then 'Paga'
            when p.vencimento < (now() at time zone 'America/Recife')::date then 'Vencida'
            when coalesce(g.quitado, 0) > 0 then 'Paga parcialmente'
            else 'Prevista' end as status
from public.parcelas p
join public.contratos c on c.id = p.contrato_id
join public.casos k on k.id = c.caso_id
left join (select parcela_id, sum(valor) as recebido, sum(valor - acrescimos + desconto) as quitado
           from public.pagamentos where not estornado group by parcela_id) g on g.parcela_id = p.id;
revoke all on public.v_parcelas from anon, authenticated;
grant select on public.v_parcelas to authenticated, service_role;

-- ===================== CADASTRO RÁPIDO (grava tudo ou nada) =====================
create function public.cadastro_rapido(dados jsonb) returns bigint
language plpgsql set search_path = '' as $$
declare v_pessoa bigint; v_atend bigint; v_contraria bigint;
begin
  v_pessoa := (dados->>'pessoa_id')::bigint;
  if v_pessoa is null then
    insert into public.pessoas (nome, cpf_cnpj, telefone, email)
    values (dados->>'nome', nullif(dados->>'cpf_cnpj',''), nullif(dados->>'telefone',''), nullif(dados->>'email','')) returning id into v_pessoa;
  end if;
  insert into public.atendimentos (resumo, areas, existe_prazo, advogado_id, data_retorno, status, prioridade)
  values (dados->>'resumo', array[dados->>'area'], dados->>'existe_prazo', (dados->>'advogado_id')::uuid,
          (dados->>'data_retorno')::date, dados->>'status', dados->>'prioridade') returning id into v_atend;
  insert into public.vinculos (pessoa_id, atendimento_id, lado, papel)
  values (v_pessoa, v_atend, 'Cliente', 'Cliente principal');
  if coalesce(dados->>'contraria','') <> '' then
    insert into public.pessoas (nome, confirmacao) values (dados->>'contraria', 'Informado pelo cliente')
    returning id into v_contraria;
    insert into public.vinculos (pessoa_id, atendimento_id, lado) values (v_contraria, v_atend, 'Parte contrária');
  end if;
  return v_atend;
end $$;

-- ===================== ARQUIVOS (bucket privado) =====================
insert into storage.buckets (id, name, public) values ('documentos', 'documentos', false);
create policy "arquivos enviar" on storage.objects for insert to authenticated
  with check (bucket_id = 'documentos'
    and public.tem_perfil('administrador,advogado,financeiro,atendimento,estagiario'));
create policy "arquivos baixar" on storage.objects for select to authenticated
  using (bucket_id = 'documentos'
    and exists (select 1 from public.anexos a where a.caminho = storage.objects.name));
