-- Troca de senha obrigatória e Google Agenda. Rode no SQL Editor DEPOIS do versao3.sql.
-- Não apaga dados de clientes. Pode rodar mais de uma vez.

alter table public.perfis add column if not exists trocar_senha boolean not null default false;

-- quem está com senha provisória não enxerga nem grava nada até trocar (vale também fora das telas)
create or replace function public.meu_perfil() returns text
language sql stable security definer set search_path = '' as
$$ select perfil from public.perfis where id = auth.uid() and ativo and not trocar_senha $$;

-- a marca só sai quando a senha realmente muda no Supabase
create or replace function public.senha_alterada() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  if new.encrypted_password is distinct from old.encrypted_password then
    update public.perfis set trocar_senha = false where id = new.id;
  end if;
  return new;
end $$;
drop trigger if exists ao_trocar_senha on auth.users;
create trigger ao_trocar_senha after update on auth.users
for each row execute function public.senha_alterada();

-- o administrador marca a senha como provisória e derruba as sessões abertas da pessoa
create or replace function public.exigir_troca_senha(p_id uuid) returns boolean
language plpgsql security definer set search_path = '' as $$
begin
  if coalesce(public.meu_perfil(), '') <> 'administrador' or p_id = auth.uid() then
    raise exception 'TRAVA: só um administrador pode fazer isso, e não com o próprio login';
  end if;
  update public.perfis set trocar_senha = true where id = p_id;
  if not found then
    return false;
  end if;
  begin
    delete from auth.sessions where user_id = p_id;
  exception when others then
    raise warning 'não foi possível encerrar as sessões';
  end;
  return true;
end $$;
revoke execute on function public.exigir_troca_senha(uuid) from public, anon;
grant execute on function public.exigir_troca_senha(uuid) to authenticated;

-- o que vai para a agenda. Usada pelo sistema (usuário logado) e pelo robô (token).
-- Registro restrito segue sem descrição e sem o nome do caso.
create or replace function public.agenda_itens(p_token text default null) returns jsonb
language plpgsql security definer set search_path = '' as $$
begin
  if p_token is not null then
    perform public.conferir_token_avisos(p_token);
  elsif not public.tem_perfil('administrador,advogado,atendimento,estagiario') then
    raise exception 'TRAVA: sem permissão para sincronizar a agenda';
  end if;
  return (
    with itens as (
      select 'bcp' || p.id as id, p.data_final as data, p.hora::text as hora, p.tipo, p.descricao,
             k.titulo as caso, k.numero_processo as processo, pf.nome as responsavel,
             p.status = 'Concluído' as feito,
             coalesce(k.sigilo, 'Normal') = 'Restrito' or coalesce(a.sigilo, 'Normal') = 'Restrito' as restrito
      from public.prazos p
      left join public.casos k on k.id = p.caso_id
      left join public.atendimentos a on a.id = p.atendimento_id
      left join public.perfis pf on pf.id = p.responsavel_id
      where p.data_final is not null and p.status <> 'Cancelado' and p.tipo <> 'Movimentação'
      union all
      select 'bcc' || k.id, (k.data_limite at time zone 'America/Recife')::date, null, 'Protocolo',
             'Limite de protocolo', k.titulo, null, pf.nome, false, k.sigilo = 'Restrito'
      from public.casos k
      left join public.perfis pf on pf.id = k.responsavel_id
      where k.data_limite is not null and coalesce(k.numero_processo, '') = '' and not k.arquivado
        and k.etapa not in ('Arquivado', 'Encerrado', 'Cancelado ou não recomendado')
    )
    select coalesce(jsonb_agg(jsonb_build_object(
             'id', id, 'data', data, 'hora', hora, 'tipo', tipo, 'feito', feito, 'restrito', restrito,
             'responsavel', responsavel,
             'descricao', case when restrito then null else descricao end,
             'caso', case when restrito then null else caso end,
             'processo', case when restrito then null else processo end) order by data, id), '[]'::jsonb)
    from itens
  );
end $$;
revoke execute on function public.agenda_itens(text) from public;
grant execute on function public.agenda_itens(text) to anon, authenticated;

notify pgrst, 'reload schema';
