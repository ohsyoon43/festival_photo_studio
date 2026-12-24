import base64, hashlib, hmac, io, json, os, re, uuid, zipfile
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components
from supabase import create_client

from convert import convert

ROOT = Path(__file__).parent
VIEW = st.query_params.get("view", "admin")
st.set_page_config(page_title="축제 사진관", layout="wide")


@st.cache_data
def display_page(url, key):
    cfg = {"url": url, "key": key}
    for name, file in [("frame", "frame"), ("frameV", "frame_v"), ("glow", "glow"),
                       ("shade", "shade"), ("lamp", "lamp")]:
        raw = (ROOT / "assets" / f"{file}.png").read_bytes()
        cfg[name] = "data:image/png;base64," + base64.b64encode(raw).decode()
    return (ROOT / "display.html").read_text("utf-8").replace("__CONFIG__", json.dumps(cfg))


URL = st.secrets["SUPABASE_URL"].rstrip("/")

# ---------- 전시 화면: 업로드 창이나 메뉴가 전혀 없음 ----------
if VIEW == "display":
    st.markdown("""<style>
    header,footer,[data-testid="stToolbar"],[data-testid="stDecoration"],[data-testid="stStatusWidget"]{display:none!important}
    .stApp{background:#151d3d}.block-container{padding:0!important;max-width:100%!important}
    iframe{position:fixed;inset:0;width:100vw!important;height:100vh!important;border:0}
    </style>""", unsafe_allow_html=True)
    components.html(display_page(URL, st.secrets["SUPABASE_ANON_KEY"]), height=720)
    st.stop()


# ---------- 관리자 ----------
@st.cache_resource
def client():
    return create_client(URL, st.secrets["SUPABASE_SERVICE_KEY"])


db = client()
bucket = db.storage.from_("photos")


def digest(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 200_000).hex()


def check(password):
    rows = db.table("admin_auth").select("*").execute().data
    if not rows:
        return password == "0000"
    return hmac.compare_digest(rows[0]["hash"], digest(password, rows[0]["salt"]))


if not st.session_state.get("logged_in"):
    st.title("사진관 관리자")
    with st.form("login"):
        pw = st.text_input("비밀번호", type="password")
        if st.form_submit_button("로그인"):
            if check(pw):
                st.session_state.logged_in = True
                st.rerun()
            st.error("비밀번호가 맞지 않아요.")
    st.stop()


def rows(deleted=False):
    return (db.table("photos").select("*").eq("deleted", deleted)
            .order("position").order("id").execute().data)


def update(pid, **values):
    db.table("photos").update(values).eq("id", pid).execute()


def move(pid, index):
    others = [p for p in rows() if p["id"] != pid]
    index = max(0, min(index, len(others)))
    before = others[index - 1]["position"] if index else None
    after = others[index]["position"] if index < len(others) else None
    if before is None:
        pos = (after or 0) - 1
    elif after is None:
        pos = before + 1
    else:
        pos = (before + after) / 2
    update(pid, position=pos)


def upload(name, data):
    full, thumb, portrait = convert(name, data)
    key = uuid.uuid4().hex
    paths = [f"{key}.jpg", f"{key}_s.jpg"]
    try:
        for path, body in zip(paths, [full, thumb]):
            bucket.upload(path, body, {"content-type": "image/jpeg", "cache-control": "31536000"})
        last = db.table("photos").select("position").order("position", desc=True).limit(1).execute().data
        db.table("photos").insert({"path": paths[0], "thumb": paths[1], "portrait": portrait,
                                   "name": Path(name).stem.lower(),
                                   "position": last[0]["position"] + 1 if last else 1}).execute()
    except Exception:
        bucket.remove(paths)
        raise


def make_zip(photos, numbered):
    out, used = io.BytesIO(), set()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_STORED) as z:
        for order, p in enumerate(photos, 1):
            base = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", p["caption"]).strip(" .") or f"{p['id']:03}"
            if numbered:
                base = f"{order:03}_{base}"
            name, n = base, 2
            while name.lower() in used:
                name, n = f"{base} ({n})", n + 1
            used.add(name.lower())
            z.writestr(f"축제사진/{name}.jpg", bucket.download(p["path"]))
    return out.getvalue()


# 업로드 창은 파일을 3개씩만 보여줘서, 전체 전송 상황을 따로 집계해 표시
PROGRESS = """
<div style="font:15px sans-serif;color:#888"><div id="t"></div>
<progress id="b" max="1" value="0" style="width:100%;height:16px"></progress></div>
<script>
const P = window.parent;
if (!P.__upl) {
  const s = P.document.createElement('script');
  s.textContent = `(() => {
    const files = window.__upl = new Map(); let n = 0;
    const open = XMLHttpRequest.prototype.open, send = XMLHttpRequest.prototype.send;
    XMLHttpRequest.prototype.open = function (m, u, ...r) { this.__up = m === 'PUT' && String(u).includes('upload_file'); return open.call(this, m, u, ...r) };
    XMLHttpRequest.prototype.send = function (body) {
      if (this.__up) {
        if ([...files.values()].every(f => f.end)) files.clear();
        const f = {p: 0, end: false, ok: false}; files.set(++n, f);
        this.upload.addEventListener('progress', e => { if (e.lengthComputable) f.p = e.loaded / e.total });
        this.addEventListener('loadend', () => { f.end = true; f.ok = this.status >= 200 && this.status < 300 });
      }
      return send.call(this, body);
    };
  })()`;
  P.document.head.appendChild(s);
}
setInterval(() => {
  const all = [...P.__upl.values()], ok = all.filter(f => f.ok).length, bad = all.filter(f => f.end && !f.ok).length;
  document.getElementById('b').value = all.length ? all.reduce((a, f) => a + (f.ok ? 1 : f.p * 0.99), 0) / all.length : 0;
  document.getElementById('t').textContent = all.length ? `사진 준비: ${ok} / ${all.length}장 완료` + (bad ? ` · ${bad}장 실패` : '') : '사진을 선택하면 준비 상황이 여기에 표시돼요';
}, 300);
</script>
"""


def settings():
    return db.table("settings").select("*").eq("id", 1).single().execute().data


def setting(**values):
    db.table("settings").update(values).eq("id", 1).execute()


@st.fragment(run_every=3)
def controls():
    """전시 제어: 왼쪽에 항상 보이고 3초마다 현재 상태를 갱신"""
    s, count = settings(), len(rows())
    total = max(1, (count + 5) // 6)
    st.metric("현재 슬라이드", f"{min(s['current_page'] + 1, total)} / {total}", f"사진 {count}장", delta_color="off")

    def go(direction, to=None):
        setting(nav=s["nav"] + 1, nav_dir=direction, nav_to=to)

    a, b = st.columns(2)
    a.button("◀ 이전", on_click=go, args=(-1,), use_container_width=True)
    b.button("다음 ▶", on_click=go, args=(1,), use_container_width=True)
    st.button("▶ 자동 넘김 다시 시작" if s["paused"] else "⏸ 자동 넘김 일시정지",
              on_click=setting, kwargs={"paused": not s["paused"]}, use_container_width=True)
    target = st.number_input("슬라이드 번호", 1, total, 1)
    st.button("이 슬라이드로 이동", on_click=go, args=(1, target - 1), use_container_width=True)


with st.sidebar:
    st.header("전시 제어")
    controls()
    st.divider()
    st.link_button("전시 화면 열기", "?view=display&embed=true", use_container_width=True)
    if st.button("로그아웃", use_container_width=True):
        st.session_state.clear()
        st.rerun()

st.title("사진관 관리자")
if check("0000"):
    st.warning("초기 비밀번호를 쓰고 있어요. 설정에서 바꿔 주세요.")
tab_up, tab_list, tab_set = st.tabs(["📤 업로드", "🖼️ 사진 관리", "⚙️ 설정"])

with tab_up:
    st.session_state.setdefault("round", 0)
    if "result" in st.session_state:
        st.success(st.session_state.pop("result"))
    files = st.file_uploader("CR2 · JPG · PNG 사진을 끌어다 놓으세요 (한 번에 10장 안팎)",
                             type=["cr2", "jpg", "jpeg", "png"], accept_multiple_files=True,
                             key=f"up{st.session_state.round}")
    components.html(PROGRESS, height=56)
    if files:
        with st.expander(f"준비된 사진 {len(files)}장 전체 보기"):
            st.text("\n".join(f"✅ {f.name}" for f in files))
    again = st.checkbox("이미 올린 것과 이름이 같아도 올리기")
    if st.button("업로드", type="primary", disabled=not files):
        # 같은 이름의 CR2와 JPG가 있으면 JPG 하나만 사용
        picked = {}
        for f in sorted(files, key=lambda f: f.name.lower().endswith(".cr2")):
            picked.setdefault(Path(f.name).stem.lower(), f)
        existing = set() if again else {p.get("name") for p in rows()}
        todo = [f for stem, f in picked.items() if stem not in existing]
        bar, done, failed = st.progress(0.0, "준비 중"), 0, []
        for i, f in enumerate(todo, 1):
            bar.progress((i - 1) / len(todo), f"{i} / {len(todo)} 처리 중: {f.name}")
            try:
                upload(f.name, f.getvalue())
                done += 1
            except Exception as e:
                failed.append(f"{f.name}: {e}")
        summary = f"{done}장 완료 · 중복 {len(files) - len(todo)}개 건너뜀"
        if failed:
            bar.empty()
            st.warning(summary)
            st.error("실패한 파일 (업로드를 다시 누르면 다시 시도해요)\n\n" + "\n\n".join(failed))
        else:
            st.session_state.result = summary
            st.session_state.round += 1
            st.rerun()

photos = rows()

with tab_list:
    query = st.text_input("번호 또는 문구 검색").strip()
    found = [(i, p) for i, p in enumerate(photos, 1)
             if not query or query in p["caption"] or query.lstrip("0") == str(p["id"])]
    pages = max(1, (len(found) + 11) // 12)
    page = st.number_input(f"페이지 (전체 {pages}쪽, 사진 {len(photos)}장)", 1, pages, 1)
    cols = st.columns(4)
    for n, (order, p) in enumerate(found[(page - 1) * 12: page * 12]):
        pid = p["id"]
        with cols[n % 4].container(border=True):
            st.image(bucket.get_public_url(p["thumb"]))
            st.caption(f"No. {pid:03} / 전시 순서 {order}")
            st.text_input("문구", p["caption"], max_chars=20, key=f"c{pid}",
                          on_change=lambda i=pid: update(i, caption=st.session_state[f"c{i}"].strip()))
            to = st.number_input("옮길 순서", 1, len(photos), order, key=f"o{pid}_{order}")
            a, b, c = st.columns(3)
            if a.button("이동", key=f"m{pid}"):
                move(pid, to - 1); st.rerun()
            if b.button("맨 앞", key=f"f{pid}"):
                move(pid, 0); st.rerun()
            if c.button("삭제", key=f"d{pid}"):
                update(pid, deleted=True); st.rerun()
    with st.expander("휴지통"):
        for p in rows(deleted=True):
            if st.button(f"No. {p['id']:03} {p['caption']} 되돌리기", key=f"r{p['id']}"):
                update(p["id"], deleted=False); st.rerun()
    st.divider()
    numbered = st.checkbox("파일명 앞에 전시 순서 번호 붙이기")
    if st.button("JPG 전체 다운로드 준비", disabled=not photos):
        with st.spinner("압축 파일을 만드는 중"):
            st.session_state.zip = make_zip(photos, numbered)
    if "zip" in st.session_state:
        st.download_button("ZIP 저장", st.session_state.zip, "축제사진.zip", "application/zip")

with tab_set:
    s = settings()
    st.subheader("전시 화면")
    new_first = st.toggle("새 사진을 다음 슬라이드에 먼저 보여주기", s["new_first"])
    light = st.slider("조명 밝기", 0, 100, s["light"])
    if new_first != s["new_first"] or light != s["light"]:
        setting(new_first=new_first, light=light)
    st.divider()
    st.subheader("비밀번호")
    with st.form("password", clear_on_submit=True):
        old = st.text_input("현재 비밀번호", type="password")
        new = st.text_input("새 비밀번호 (4자 이상)", type="password")
        again = st.text_input("새 비밀번호 확인", type="password")
        if st.form_submit_button("비밀번호 바꾸기"):
            if not check(old):
                st.error("현재 비밀번호가 맞지 않아요.")
            elif len(new) < 4 or new != again:
                st.error("4자 이상으로, 두 칸을 똑같이 입력해 주세요.")
            else:
                salt = os.urandom(16).hex()
                db.table("admin_auth").upsert({"id": 1, "salt": salt, "hash": digest(new, salt)}).execute()
                st.success("비밀번호를 바꿨어요.")
    st.divider()
    st.subheader("전체 비우기")
    sure = st.checkbox("모든 사진을 지우는 것을 확인했어요 (되돌릴 수 없어요)")
    if st.button("전체 비우기", disabled=not sure):
        every = rows() + rows(deleted=True)
        if every:
            bucket.remove([path for p in every for path in (p["path"], p["thumb"])])
            db.table("photos").delete().in_("id", [p["id"] for p in every]).execute()
        st.session_state.pop("zip", None)
        st.rerun()
