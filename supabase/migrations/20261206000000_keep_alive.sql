-- =====================================================================
-- Keep-alive : empêche la mise en pause automatique du projet Supabase gratuit
-- (pause après 7 jours sans activité).
--
-- Appelée une fois par jour par :
--   • .github/workflows/supabase-keep-alive.yml   (GitHub Actions)
--   • netlify/functions/supabase-keep-alive.mts    (fonction planifiée Netlify, secours)
--
-- La fonction ÉCRIT une ligne : une vraie transaction en base, donc une activité
-- comptabilisée sans ambiguïté par Supabase (contrairement à une simple lecture
-- filtrée par la RLS, ou à pg_cron qui est interne et ne compte pas).
--
-- Sans danger : une seule ligne, aucune donnée utilisateur, appelable avec la clé
-- publique (anon) mais uniquement via cette fonction (la table n'a aucune politique RLS).
-- SQL Editor → coller → Run (idempotent : peut être relancé).
-- =====================================================================

create table if not exists public.keep_alive (
  id                 smallint primary key default 1 check (id = 1),
  derniere_activite  timestamptz not null default now(),
  nb_appels          bigint not null default 0,
  source             text
);

alter table public.keep_alive enable row level security;
-- Aucune politique : ni anon ni authenticated ne peuvent lire/écrire la table directement.
revoke all on public.keep_alive from anon, authenticated;

create or replace function public.keep_alive(p_source text default null)
returns timestamptz
language plpgsql
security definer
set search_path = public
as $$
declare
  v timestamptz;
begin
  insert into public.keep_alive as k (id, derniere_activite, nb_appels, source)
  values (1, now(), 1, left(coalesce(p_source, 'inconnu'), 40))
  on conflict (id) do update
    set derniere_activite = now(),
        nb_appels         = k.nb_appels + 1,
        source            = left(coalesce(p_source, 'inconnu'), 40)
  returning derniere_activite into v;
  return v;
end;
$$;

revoke all on function public.keep_alive(text) from public;
grant execute on function public.keep_alive(text) to anon, authenticated;

-- Durcissement (projets déjà installés) : search_path fixe sur les fonctions déclencheurs
-- (avertissement « function_search_path_mutable » du linter Supabase).
alter function public.maj_horodatage() set search_path = public;
alter function public.verifier_proprietaire() set search_path = public;

-- Vérification : select * from public.keep_alive;
