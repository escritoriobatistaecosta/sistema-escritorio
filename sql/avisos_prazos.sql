-- Avisos de prazo por e-mail. Rode no SQL Editor DEPOIS do banco.sql. Não apaga dados.
-- Pode rodar mais de uma vez.

create table if not exists public.avisos_config (
  id int primary key default 1 check (id = 1),
  token_hash text not null
);
create table if not exists public.avisos_enviados (
  chave text not null,          -- 'prazo:12' ou 'protocolo:3'
  data_limite date not null,    -- se a data mudar, o aviso recomeça
  marco int not null,           -- 7, 3, 1, 0 dias ou -1 (vencido)
  email text not null,
  enviado_em timestamptz not null default now(),
  primary key (chave, data_limite, marco, email)
);
alter table public.avisos_config enable row level security;
alter table public.avisos_enviados enable row level security;
revoke all on public.avisos_config, public.avisos_enviados from anon, authenticated;

-- gera a senha do robô de avisos; só funciona no SQL Editor
create or replace function public.novo_token_avisos() returns text
language plpgsql security definer set search_path = '' as $$
declare t text := replace(gen_random_uuid()::text || gen_random_uuid()::text, '-', '');
begin
  insert into public.avisos_config (id, token_hash)
  values (1, encode(sha256(convert_to(t, 'UTF8')), 'hex'))
  on conflict (id) do update set token_hash = excluded.token_hash;
  return t;
end $$;
revoke execute on function public.novo_token_avisos() from public, anon, authenticated;

create or replace function public.conferir_token_avisos(p_token text) returns void
language plpgsql security definer set search_path = '' as $$
begin
  if not exists (select 1 from public.avisos_config
                 where token_hash = encode(sha256(convert_to(coalesce(p_token, ''), 'UTF8')), 'hex')) then
    raise exception 'token de avisos inválido';
  end if;
end $$;
revoke execute on function public.conferir_token_avisos(text) from public, anon, authenticated;

-- o que precisa ser avisado hoje, um item por destinatário
create or replace function public.avisos_pendentes(p_token text) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare hoje date := (now() at time zone 'America/Recife')::date;
begin
  perform public.conferir_token_avisos(p_token);
  return (
    with itens as (
      select 'prazo:' || p.id as chave, p.data_final as data_limite, p.hora::text as hora, p.tipo, p.descricao,
             k.titulo as caso, k.numero_processo as processo, p.responsavel_id,
             coalesce(k.sigilo, 'Normal') = 'Restrito' or coalesce(a.sigilo, 'Normal') = 'Restrito' as restrito
      from public.prazos p
      left join public.casos k on k.id = p.caso_id
      left join public.atendimentos a on a.id = p.atendimento_id
      where p.status = 'Pendente' and p.data_final is not null and p.tipo <> 'Movimentação'
      union all
      select 'protocolo:' || k.id, (k.data_limite at time zone 'America/Recife')::date, null, 'Limite de protocolo',
             coalesce(k.providencia, 'Protocolar a demanda'), k.titulo, null, k.responsavel_id, k.sigilo = 'Restrito'
      from public.casos k
      where k.data_limite is not null and coalesce(k.numero_processo, '') = '' and not k.arquivado
        and k.etapa not in ('Arquivado', 'Encerrado', 'Cancelado ou não recomendado')
    ), marcados as (
      select i.*, i.data_limite - hoje as dias,
             case when i.data_limite < hoje then -1 when i.data_limite = hoje then 0
                  when i.data_limite - hoje <= 1 then 1 when i.data_limite - hoje <= 3 then 3 else 7 end as marco
      from itens i where i.data_limite - hoje <= 7
    ), destinos as (
      -- o responsável; sem responsável ativo, todos os administradores
      select m.*, u.email, pf.nome, false as sem_responsavel
      from marcados m
      join public.perfis pf on pf.id = m.responsavel_id and pf.ativo
      join auth.users u on u.id = pf.id
      union all
      select m.*, u.email, pf.nome, true
      from marcados m
      join public.perfis pf on pf.perfil = 'administrador' and pf.ativo
      join auth.users u on u.id = pf.id
      where not exists (select 1 from public.perfis r where r.id = m.responsavel_id and r.ativo)
    )
    select coalesce(jsonb_agg(to_jsonb(d) - 'responsavel_id' order by d.email, d.data_limite, d.chave), '[]'::jsonb)
    from destinos d
    where d.email is not null and not exists (
      select 1 from public.avisos_enviados e
      where e.chave = d.chave and e.data_limite = d.data_limite and e.marco = d.marco and e.email = d.email)
  );
end $$;

create or replace function public.registrar_avisos(p_token text, p_itens jsonb) returns int
language plpgsql security definer set search_path = '' as $$
declare n int;
begin
  perform public.conferir_token_avisos(p_token);
  insert into public.avisos_enviados (chave, data_limite, marco, email)
  select x.chave, x.data_limite, x.marco, x.email
  from jsonb_to_recordset(p_itens) as x(chave text, data_limite date, marco int, email text)
  on conflict do nothing;
  get diagnostics n = row_count;
  return n;
end $$;

revoke execute on function public.avisos_pendentes(text), public.registrar_avisos(text, jsonb) from public, authenticated;
grant execute on function public.avisos_pendentes(text), public.registrar_avisos(text, jsonb) to anon;
