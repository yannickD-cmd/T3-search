create schema if not exists veille_t3;
revoke all on schema veille_t3 from public, anon, authenticated;
set local search_path to veille_t3;
create table if not exists runs (
    id text primary key,
    started text not null,
    coverage text not null
);
create table if not exists publications (
    key_id text primary key,
    home text not null,
    source text not null,
    url text not null,
    first_seen text not null,
    last_seen text not null,
    active integer not null,
    payload text not null
);
create index if not exists publications_home on publications(home);
create table if not exists versions (
    run_id text not null references runs(id),
    key_id text not null references publications(key_id),
    payload text not null,
    primary key(run_id, key_id)
);
create index if not exists versions_publication on versions(key_id);
create table if not exists events (
    run_id text not null references runs(id),
    home text not null,
    kind text not null,
    payload text not null,
    reported text,
    notified text,
    primary key(run_id, home)
);
alter table veille_t3.runs enable row level security;
alter table veille_t3.publications enable row level security;
alter table veille_t3.versions enable row level security;
alter table veille_t3.events enable row level security;
revoke all on all tables in schema veille_t3 from public, anon, authenticated;
