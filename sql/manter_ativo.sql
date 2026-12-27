-- Rode no SQL Editor (depois do banco.sql). Não apaga nada.
-- Uma única linha, atualizada pelo GitHub Actions para o projeto ter atividade no banco.
create table public.batimento (
  id int primary key default 1 check (id = 1),
  ultimo timestamptz not null default now()
);
insert into public.batimento default values;
alter table public.batimento enable row level security;
revoke all on public.batimento from anon, authenticated;

-- a chave publishable só consegue fazer isto: atualizar a hora do último batimento
create function public.manter_ativo() returns timestamptz
language sql security definer set search_path = '' as
$$ update public.batimento set ultimo = now() where id = 1 returning ultimo $$;
revoke execute on function public.manter_ativo() from public;
grant execute on function public.manter_ativo() to anon;
