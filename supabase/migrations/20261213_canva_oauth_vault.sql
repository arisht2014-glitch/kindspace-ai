-- Aurelora persistent Canva OAuth token vault.
-- Run this in Supabase SQL Editor. The encrypted payload contains the Canva
-- access token and rotating refresh token. No client/anon access is granted.

create table if not exists public.canva_oauth_tokens (
    id text primary key check (id = 'primary'),
    encrypted_payload text not null,
    expires_at double precision not null default 0,
    refresh_lock_until timestamptz,
    updated_at timestamptz not null default now()
);

alter table public.canva_oauth_tokens enable row level security;

revoke all on table public.canva_oauth_tokens from public, anon, authenticated;
grant select, insert, update, delete on table public.canva_oauth_tokens to service_role;

create or replace function public.claim_canva_oauth_refresh(
    p_lock_seconds integer default 60
)
returns boolean
language plpgsql
security definer
set search_path = ''
as $$
declare
    claimed boolean := false;
begin
    update public.canva_oauth_tokens
       set refresh_lock_until = now()
           + make_interval(secs => greatest(15, least(coalesce(p_lock_seconds, 60), 180)))
     where id = 'primary'
       and (refresh_lock_until is null or refresh_lock_until < now())
    returning true into claimed;

    return coalesce(claimed, false);
end;
$$;

revoke all on function public.claim_canva_oauth_refresh(integer) from public, anon, authenticated;
grant execute on function public.claim_canva_oauth_refresh(integer) to service_role;
