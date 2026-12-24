import base64, hashlib, hmac, io, json, os, re, unicodedata, zipfile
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
    .stApp{background:#151d3d!important}.block-container{padding:0!important;max-width:100%!important}
    iframe{position:fixed;inset:0;width:100vw!important;height:100vh!important;border:0}
    </style>""", unsafe_allow_html=True)
    components.html(display_page(URL, st.secrets["SUPABASE_ANON_KEY"]), height=720)
    st.stop()


# ---------- 관리자 ----------
@st.cache_resource
def client():
    return create_client(URL, st.secrets["SUPABASE_SERVICE_KEY"])
