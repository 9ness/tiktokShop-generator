"""Voice library — list cloned voices and placeholder for cloning."""

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent.parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from dotenv import load_dotenv
load_dotenv(_ROOT / ".env")

import os

import streamlit as st
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from src.config import DB_URL
from src.db.models import Voice

st.set_page_config(page_title="Voces", layout="wide")

@st.cache_resource
def get_engine():
    return create_engine(DB_URL)

_engine = get_engine()
st.title("Voces clonadas")

# ── Existing voices ────────────────────────────────────────────────────────────
with Session(_engine) as s:
    voices = s.query(Voice).order_by(Voice.name).all()

if voices:
    rows = [{
        "ID": v.id,
        "Nombre": v.name,
        "Minimax Voice ID": v.minimax_voice_id,
        "Idioma": v.language,
        "Tags": ", ".join(v.tags or []),
        "Creado": v.created_at.strftime("%d/%m/%Y") if v.created_at else "—",
    } for v in voices]
    st.dataframe(rows, use_container_width=True, hide_index=True)
else:
    st.info("No tienes voces clonadas. Clona una voz en el formulario de abajo.")

st.divider()

# ── Clone new voice ────────────────────────────────────────────────────────────
st.subheader("Clonar nueva voz")

has_key = bool(os.getenv("MINIMAX_API_KEY", "").strip())
if not has_key:
    st.warning("**MINIMAX_API_KEY** no configurada en `.env`.", icon="⚠️")

with st.form("clone_voice_form"):
    col1, col2 = st.columns(2)
    name = col1.text_input("Nombre de la voz", placeholder="Ej: Mi voz ES")
    language = col2.selectbox("Idioma", ["es", "en", "pt"])

    tags_raw = st.text_input("Tags (separados por coma)", placeholder="natural, femenino, joven")
    sample = st.file_uploader(
        "Muestra de voz (MP3, mín. 10 segundos)",
        type=["mp3", "wav", "m4a"],
    )

    submitted = st.form_submit_button(
        "Clonar voz en Minimax",
        type="primary",
        disabled=not has_key,
    )

    if submitted and name and sample:
        st.info("Clonación de voz disponible en Fase 2 (pipeline completo).", icon="🔧")

st.divider()
with st.expander("¿Cómo funciona la clonación?"):
    st.markdown("""
    1. Graba o sube un audio de **al menos 10 segundos** de tu voz hablando claramente.
    2. Sube el archivo MP3 en el formulario de arriba.
    3. La app lo envía a **Minimax** y guarda el `voice_id` resultante en la base de datos.
    4. Desde ese momento puedes seleccionar esa voz en el wizard de generación.

    **Recomendaciones:**
    - Audio limpio, sin música de fondo
    - Habla en el idioma en que vas a generar los videos
    - Tono natural, como hablarías en un TikTok
    """)
