create table photos (
  id bigint generated always as identity primary key,  -- 자동 번호(안 바뀜)
  position double precision not null,
  name text not null default '',            -- 원본 파일 이름(중복 방지)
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
  nav_dir int not null default 1,
  nav_to int,                                -- 바로 이동할 슬라이드
  current_page int not null default 0        -- 전시 화면이 알려 주는 현재 슬라이드
);
insert into settings (id) values (1);
create table admin_auth (id int primary key default 1, salt text, hash text);

alter table photos enable row level security;
alter table settings enable row level security;
alter table admin_auth enable row level security;   -- 공개 정책 없음
create policy "read photos" on photos for select using (not deleted);
create policy "read settings" on settings for select using (true);

-- 전시 화면은 '현재 슬라이드 번호'만 기록할 수 있음
create function report_page(n int) returns void language sql security definer set search_path = public
as $$ update settings set current_page = n where id = 1 $$;
grant execute on function report_page(int) to anon;

grant select on photos, settings to anon;
grant all on photos, settings, admin_auth to service_role;

insert into storage.buckets (id, name, public) values ('photos','photos',true);
