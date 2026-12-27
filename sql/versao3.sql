-- Intimações, andamentos, feriados e listas por tipo de ação.
-- Rode no SQL Editor DEPOIS do banco.sql e do avisos_prazos.sql. Não apaga dados; pode repetir.

alter table public.perfis add column if not exists oab_numero text;
alter table public.perfis add column if not exists oab_uf text;

create table if not exists public.intimacoes (
  id bigint generated always as identity primary key,
  comunicacao_id text not null unique,
  data_disponibilizacao date not null,
  numero_processo text, tribunal text, orgao text, tipo text, texto text, link text,
  advogado_id uuid references public.perfis(id),
  caso_id bigint references public.casos(id),
  lida boolean not null default false,
  criado_em timestamptz not null default now()
);
create table if not exists public.andamentos (
  id bigint generated always as identity primary key,
  caso_id bigint not null references public.casos(id),
  data_hora timestamptz not null,
  codigo int not null default 0,
  nome text not null,
  criado_em timestamptz not null default now(),
  unique (caso_id, data_hora, codigo, nome)
);
create table if not exists public.feriados (
  id bigint generated always as identity primary key,
  data date not null,
  descricao text not null check (trim(descricao) <> ''),
  tribunal text not null default 'Todos',
  arquivado boolean not null default false,
  unique (data, tribunal)
);
create table if not exists public.listas (
  id bigint generated always as identity primary key,
  area text not null default 'Todas',
  tipo text not null default 'Documento' check (tipo in ('Documento','Tarefa')),
  descricao text not null check (trim(descricao) <> ''),
  dias int not null default 7 check (dias >= 0),
  arquivado boolean not null default false
);

-- ===== permissões =====
revoke all on public.intimacoes, public.andamentos, public.feriados, public.listas from anon, authenticated;
grant select, insert, update on public.intimacoes, public.andamentos, public.feriados, public.listas to authenticated, service_role;
alter table public.intimacoes enable row level security;
alter table public.andamentos enable row level security;
alter table public.feriados enable row level security;
alter table public.listas enable row level security;

do $$
declare r record;
begin
  for r in select policyname, tablename from pg_policies
           where schemaname = 'public' and tablename in ('intimacoes','andamentos','feriados','listas')
  loop execute format('drop policy %I on public.%I', r.policyname, r.tablename); end loop;
end $$;

create policy acesso on public.intimacoes for all to authenticated
  using (public.tem_perfil('administrador,advogado,atendimento,estagiario')
         and (caso_id is null or exists (select 1 from public.casos k where k.id = caso_id)))
  with check (public.tem_perfil('administrador,advogado,atendimento,estagiario')
         and (caso_id is null or exists (select 1 from public.casos k where k.id = caso_id)));
create policy ler on public.andamentos for select to authenticated
  using (public.meu_perfil() is not null and exists (select 1 from public.casos k where k.id = caso_id));
create policy incluir on public.andamentos for insert to authenticated
  with check (public.tem_perfil('administrador,advogado,atendimento,estagiario')
         and exists (select 1 from public.casos k where k.id = caso_id));
create policy ler on public.feriados for select to authenticated using (public.meu_perfil() is not null);
create policy gravar on public.feriados for all to authenticated
  using (public.tem_perfil('administrador,advogado')) with check (public.tem_perfil('administrador,advogado'));
create policy ler on public.listas for select to authenticated using (public.meu_perfil() is not null);
create policy gravar on public.listas for all to authenticated
  using (public.tem_perfil('administrador,advogado')) with check (public.tem_perfil('administrador,advogado'));

drop trigger if exists historico on public.intimacoes;
create trigger historico after update on public.intimacoes for each row execute function public.registrar_historico();

-- ===== robô (GitHub Actions), protegido pelo mesmo token dos avisos =====
create or replace function public.oabs_monitoradas(p_token text) returns jsonb
language plpgsql security definer set search_path = '' as $$
begin
  perform public.conferir_token_avisos(p_token);
  return (select coalesce(jsonb_agg(jsonb_build_object('advogado_id', id, 'numero', oab_numero, 'uf', oab_uf)), '[]'::jsonb)
          from public.perfis where ativo and coalesce(oab_numero, '') <> '' and coalesce(oab_uf, '') <> '');
end $$;

-- grava só o que é novo, liga ao processo pelo número e devolve quem avisar
create or replace function public.registrar_intimacoes(p_token text, p_itens jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare saida jsonb;
begin
  perform public.conferir_token_avisos(p_token);
  with novos as (
    insert into public.intimacoes (comunicacao_id, data_disponibilizacao, numero_processo, tribunal, orgao, tipo, texto,
                                   link, advogado_id, caso_id)
    select x.comunicacao_id, x.data_disponibilizacao, x.numero_processo, x.tribunal, x.orgao, x.tipo, x.texto, x.link,
           x.advogado_id,
           (select k.id from public.casos k where regexp_replace(coalesce(k.numero_processo, ''), '\D', '', 'g')
              = regexp_replace(coalesce(x.numero_processo, ''), '\D', '', 'g')
              and coalesce(x.numero_processo, '') <> '' order by k.id limit 1)
    from jsonb_to_recordset(p_itens) as x(comunicacao_id text, data_disponibilizacao date, numero_processo text,
         tribunal text, orgao text, tipo text, texto text, link text, advogado_id uuid)
    on conflict (comunicacao_id) do nothing
    returning *
  )
  select coalesce(jsonb_agg(jsonb_build_object(
           'email', u.email, 'nome', pf.nome, 'data', n.data_disponibilizacao, 'processo', n.numero_processo,
           'tribunal', n.tribunal, 'restrito', coalesce(k.sigilo, 'Normal') = 'Restrito', 'caso', k.titulo)
           order by u.email), '[]'::jsonb) into saida
  from novos n
  join public.perfis pf on pf.id = n.advogado_id and pf.ativo
  join auth.users u on u.id = pf.id
  left join public.casos k on k.id = n.caso_id;
  return saida;
end $$;

create or replace function public.processos_monitorados(p_token text) returns jsonb
language plpgsql security definer set search_path = '' as $$
begin
  perform public.conferir_token_avisos(p_token);
  return (select coalesce(jsonb_agg(jsonb_build_object('caso_id', id, 'numero', numero_processo)), '[]'::jsonb)
          from public.casos where coalesce(numero_processo, '') <> '' and not arquivado and not segredo_justica
          and sigilo = 'Normal' and etapa not in ('Arquivado','Encerrado','Cancelado ou não recomendado'));
end $$;

create or replace function public.registrar_andamentos(p_token text, p_itens jsonb) returns int
language plpgsql security definer set search_path = '' as $$
declare n int;
begin
  perform public.conferir_token_avisos(p_token);
  insert into public.andamentos (caso_id, data_hora, codigo, nome)
  select x.caso_id, x.data_hora, x.codigo, x.nome
  from jsonb_to_recordset(p_itens) as x(caso_id bigint, data_hora timestamptz, codigo int, nome text)
  on conflict do nothing;
  get diagnostics n = row_count;
  return n;
end $$;

revoke execute on function public.oabs_monitoradas(text), public.registrar_intimacoes(text, jsonb),
  public.processos_monitorados(text), public.registrar_andamentos(text, jsonb) from public, authenticated;
grant execute on function public.oabs_monitoradas(text), public.registrar_intimacoes(text, jsonb),
  public.processos_monitorados(text), public.registrar_andamentos(text, jsonb) to anon;

-- ===== dados iniciais =====
-- calendário forense do TJPE para 2027 (o recesso de 20/12 a 20/01 a calculadora já considera)
insert into public.feriados (data, descricao, tribunal)
select d::date, t, 'TJPE' from (values
  ('2027-02-08','Carnaval'), ('2027-02-09','Carnaval'), ('2027-02-10','Cinzas'), ('2027-03-25','Semana Santa'),
  ('2027-03-26','Sexta-feira Santa'), ('2027-05-28','Corpus Christi (transferido)'),
  ('2027-06-23','Judiciário estadual'), ('2027-06-24','São João'), ('2027-06-25','Judiciário estadual'),
  ('2027-06-28','Judiciário estadual'), ('2027-06-29','Judiciário estadual'), ('2027-06-30','Judiciário estadual'),
  ('2027-08-09','Dia dos Cursos Jurídicos'), ('2027-10-29','Dia do Servidor Público'),
  ('2027-11-01','Sem expediente (compensação)'), ('2027-12-08','Dia da Justiça')) as v(d, t)
on conflict do nothing;

insert into public.listas (area, tipo, descricao, dias)
select * from (values
  ('Todas','Documento','Documento de identidade e CPF',7), ('Todas','Documento','Comprovante de residência',7),
  ('Todas','Documento','Procuração assinada',7), ('Todas','Tarefa','Conferir documentos do cliente',10),
  ('Trabalhista','Documento','Carteira de trabalho',7), ('Trabalhista','Documento','Contracheques e termo de rescisão',7),
  ('Consumidor','Documento','Nota fiscal ou contrato da compra',7), ('Consumidor','Documento','Protocolos de reclamação',7),
  ('Previdenciário','Documento','Extrato CNIS',10), ('Família e sucessões','Documento','Certidão de casamento ou nascimento',10)
) as v(area, tipo, descricao, dias)
where not exists (select 1 from public.listas);
