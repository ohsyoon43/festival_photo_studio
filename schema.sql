create table photos (
  id bigint generated always as identity primary key,  -- 자동 번호(안 바뀜)
  position double precision not null,
  caption text not null default '',
  path text not null,
  thumb text not null,
  portrait boolean not null default false,
  deleted boolean not null default false
);
create table settings (
  id int primary key default 1,
  paused boolean not null default false,
  new_first boolean not null default false,
  light int not null default 100,
  nav int not null default 0,
  nav_dir int not null default 1
);
insert into settings (id) values (1);
create table admin_auth (id int primary key default 1, salt text, hash text);

alter table photos enable row level security;
alter table settings enable row level security;
alter table admin_auth enable row level security;   -- 공개 정책 없음
create policy "read photos" on photos for select using (not deleted);
create policy "read settings" on settings for select using (true);

grant select on photos, settings to anon;
grant all on photos, settings, admin_auth to service_role;

insert into storage.buckets (id, name, public) values ('photos','photos',true);
