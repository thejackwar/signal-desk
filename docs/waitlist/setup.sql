-- Waiting list storage. Run once in Supabase: SQL Editor → New query → paste → Run. Safe to run again.
-- Visitors can only add an address through join_waitlist(); nobody can read the list from the website.
-- Read it in Supabase: Table Editor → waitlist (Export → CSV).

create table if not exists public.waitlist (
  id bigint generated always as identity primary key,
  email text not null,
  consent text not null,                       -- which consent wording the person agreed to
  created_at timestamptz not null default now()
);
create unique index if not exists waitlist_email on public.waitlist (email);
alter table public.waitlist enable row level security;
revoke all on public.waitlist from public, anon, authenticated;

create or replace function public.join_waitlist(p_email text, p_consent boolean)
returns void language plpgsql security definer set search_path = '' as $$
declare
  v_email text := lower(trim(p_email));
begin
  if p_consent is not true then
    raise exception 'consent_required';
  end if;
  if v_email is null or length(v_email) > 254 or v_email !~ '^[^@[:space:]]+@[^@[:space:]]+[.][^@[:space:]]{2,}$' then
    raise exception 'invalid_email';
  end if;
  -- brake on bots: at most 300 new addresses an hour
  if (select count(*) from public.waitlist where created_at > now() - interval '1 hour') >= 300 then
    raise exception 'busy';
  end if;
  -- already on the list: same answer as a new address, so nobody can test who is on it
  insert into public.waitlist (email, consent) values (v_email, 'launch-email-v1') on conflict (email) do nothing;
end $$;
revoke all on function public.join_waitlist(text, boolean) from public;
grant execute on function public.join_waitlist(text, boolean) to anon, authenticated;
