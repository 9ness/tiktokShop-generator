"""Streamlit entry point. Run: python -m streamlit run src/ui/app.py"""

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from dotenv import load_dotenv
load_dotenv(_ROOT / ".env")

import os
from datetime import datetime

import streamlit as st
from sqlalchemy import create_engine, func
from sqlalchemy.orm import Session

from src.config import DB_URL, TIERS
from src.db.init_db import init_db
from src.db.models import Generation, Product, Account

st.set_page_config(
    page_title="TikTok Video Gen",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)

@st.cache_resource
def get_engine():
    init_db()
    return create_engine(DB_URL)


engine = get_engine()

# ── API key status banner ──────────────────────────────────────────────────────
REQUIRED_KEYS = {
    "GOOGLE_AI_API_KEY": "Google Gemini",
    "FAL_KEY": "fal.ai",
    "MINIMAX_API_KEY": "Minimax TTS",
    "MINIMAX_VOICE_ID": "Voz Minimax",
}

missing = [label for key, label in REQUIRED_KEYS.items() if not os.getenv(key)]

st.title("TikTok Shop — Video Generator")

if missing:
    st.warning(
        f"**Faltan API keys:** {', '.join(missing)}. "
        "Rellena `.env` para poder generar videos. "
        "El wizard y el coste estimado funcionan sin ellas.",
        icon="⚠️",
    )
else:
    st.success("Todas las API keys configuradas. Listo para generar.", icon="✓")

st.divider()

# ── Quick stats ────────────────────────────────────────────────────────────────
with Session(engine) as session:
    total_generations = session.query(Generation).count()
    done_generations = session.query(Generation).filter_by(status="done").count()
    total_products = session.query(Product).count()
    total_accounts = session.query(Account).count()

    cost_result = session.query(func.sum(Generation.cost_actual)).scalar()
    total_cost = cost_result or 0.0

col1, col2, col3, col4 = st.columns(4)
col1.metric("Videos generados", done_generations)
col2.metric("Productos", total_products)
col3.metric("Cuentas", total_accounts)
col4.metric("Coste total", f"${total_cost:.2f}")

st.divider()

# ── Recent generations ─────────────────────────────────────────────────────────
st.subheader("Últimas generaciones")

with Session(engine) as session:
    recent = (
        session.query(Generation)
        .order_by(Generation.created_at.desc())
        .limit(10)
        .all()
    )

if recent:
    rows = []
    for g in recent:
        rows.append({
            "ID": g.id,
            "Estado": g.status,
            "Tier": g.tier,
            "Duración": f"{g.duration_seconds}s",
            "Coste est.": f"${g.cost_estimated:.3f}" if g.cost_estimated else "—",
            "Coste real": f"${g.cost_actual:.3f}" if g.cost_actual else "—",
            "Creado": g.created_at.strftime("%d/%m %H:%M") if g.created_at else "—",
        })
    st.dataframe(rows, use_container_width=True, hide_index=True)
else:
    st.info("Aún no hay generaciones. Ve a **Generar** para crear tu primer video.")

st.divider()

# ── Quick-start guide ──────────────────────────────────────────────────────────
with st.expander("Guía rápida de inicio"):
    st.markdown("""
    1. **Rellena `.env`** con tus API keys (ver README)
    2. Ve a **Cuentas** y crea tu primera cuenta TikTok
    3. Ve a **Generar** y sube 1-5 fotos de un producto
    4. Sigue el wizard de 6 pasos — el coste se calcula en tiempo real
    5. El video aparece en `outputs/` y se sube a Google Drive automáticamente

    **Tiers disponibles:**
    """)
    for key, cfg in TIERS.items():
        st.markdown(
            f"- **{cfg['name']}** (`{key}`) — "
            f"${cfg['cost_per_second']}/s · {cfg['resolution']}"
        )
