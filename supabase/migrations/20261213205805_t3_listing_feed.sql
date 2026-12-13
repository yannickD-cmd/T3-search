-- Public display data only. Private history and event payloads stay in veille_t3.
create table public.t3_listing_feed (
    id int primary key check (id = 1),
    updated_at timestamptz not null,
    listings jsonb not null check (jsonb_typeof(listings) = 'array')
);
alter table public.t3_listing_feed enable row level security;
revoke all on public.t3_listing_feed from public, anon, authenticated;
grant select on public.t3_listing_feed to anon, t3_collector;
grant insert, update on public.t3_listing_feed to t3_collector;
create policy read_listings on public.t3_listing_feed for select to anon, t3_collector using (id = 1);
create policy publish_listings on public.t3_listing_feed for insert to t3_collector with check (id = 1);
create policy update_listings on public.t3_listing_feed for update to t3_collector using (id = 1) with check (id = 1);

create function veille_t3.publish_listings() returns void
language sql security invoker set search_path = '' as $$
    with candidates as (
        select md5(home) as id, source, url, last_seen, payload::jsonb as d
        from veille_t3.publications
        where active = 1 and payload::jsonb->>'status' in ('confirmé', 'à vérifier')
          and url like 'https://%'
    ), cards as (
        select id, jsonb_agg(jsonb_strip_nulls(jsonb_build_object(
            'source', source, 'url', url, 'seen', last_seen,
            'town', d->'town', 'postal', d->'postal', 'district', d->'district',
            'area', d->'area', 'rooms', d->'rooms', 'beds', d->'beds', 'floor', d->'floor',
            'rent', d->'total', 'hc', d->'hc', 'cc', d->'cc', 'charges', d->'charges',
            'deposit', d->'deposit', 'fees', d->'fees', 'mandatory', d->'mandatory',
            'published', d->'published', 'parking', d->'parking', 'parkingCC', d->'parking_cc',
            'furnished', d->'furnished', 'lease', d->'lease', 'available', d->'availability',
            'photo', d->'photo', 'photos', d->'photos',
            'conditions', jsonb_build_object(
                'seuil', d#>'{dossier,seuil}', 'base', d#>'{dossier,base}',
                'contrat', d#>'{dossier,contrat}', 'essai', d#>'{dossier,essai}',
                'garant', d#>'{dossier,garant}', 'plafond', d#>'{dossier,plafond}',
                'pieces', d#>'{dossier,pieces}'
            )
        )) order by (d->>'status' = 'confirmé') desc, (d->>'total')::int nulls last, source, url) as offers
        from candidates group by id
    )
    insert into public.t3_listing_feed (id, updated_at, listings)
    select 1, coalesce((select max(started)::timestamptz from veille_t3.runs), now()),
           coalesce(jsonb_agg(jsonb_build_object('id',id,'offers',offers) order by id),'[]'::jsonb)
    from cards
    on conflict (id) do update set updated_at = excluded.updated_at, listings = excluded.listings;
$$;
revoke all on function veille_t3.publish_listings() from public, anon, authenticated;
grant execute on function veille_t3.publish_listings() to t3_collector;

create function veille_t3.on_run_complete() returns trigger
language plpgsql security invoker set search_path = '' as $$
begin
    perform veille_t3.publish_listings();
    return null;
end;
$$;
revoke all on function veille_t3.on_run_complete() from public, anon, authenticated;
grant execute on function veille_t3.on_run_complete() to t3_collector;

-- Runs are inserted before the listings. Refresh only at the end of the transaction.
create constraint trigger t3_refresh_on_commit
after insert on veille_t3.runs deferrable initially deferred for each row
execute function veille_t3.on_run_complete();

select veille_t3.publish_listings();
