"""Generation history — all videos generated."""

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent.parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from dotenv import load_dotenv
load_dotenv(_ROOT / ".env")

import streamlit as st
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from src.config import DB_URL
from src.db.models import Generation, Product, Account, Voice, Hook

st.set_page_config(page_title="Histórico", layout="wide")

@st.cache_resource
def get_engine():
    return create_engine(DB_URL)

_engine = get_engine()
st.title("Histórico de generaciones")

# ── Filters ────────────────────────────────────────────────────────────────────
col1, col2, col3 = st.columns(3)
filter_status = col1.selectbox("Estado", ["Todos", "done", "pending", "generating", "failed"])
filter_tier = col2.selectbox("Tier", ["Todos", "test", "budget", "balanced", "premium"])
limit = col3.number_input("Mostrar últimas", min_value=10, max_value=500, value=50, step=10)

# ── Query ──────────────────────────────────────────────────────────────────────
with Session(_engine) as s:
    q = s.query(Generation)
    if filter_status != "Todos":
        q = q.filter_by(status=filter_status)
    if filter_tier != "Todos":
        q = q.filter_by(tier=filter_tier)
    generations = q.order_by(Generation.created_at.desc()).limit(limit).all()

    # Aggregate stats
    total = s.query(Generation).count()
    done = s.query(Generation).filter_by(status="done").count()
    failed = s.query(Generation).filter_by(status="failed").count()

    from sqlalchemy import func
    cost_sum = s.query(func.sum(Generation.cost_actual)).scalar() or 0.0

# ── Stats row ──────────────────────────────────────────────────────────────────
col1, col2, col3, col4 = st.columns(4)
col1.metric("Total", total)
col2.metric("Completados", done)
col3.metric("Fallidos", failed)
col4.metric("Coste real total", f"${cost_sum:.2f}")

st.divider()

# ── Table ──────────────────────────────────────────────────────────────────────
if not generations:
    st.info("No hay generaciones que mostrar. Crea tu primer video en la página **Generar**.")
else:
    rows = []
    for g in generations:
        rows.append({
            "ID": g.id,
            "Estado": g.status,
            "Tier": g.tier,
            "Idioma": g.language,
            "Duración": f"{g.duration_seconds}s",
            "Clips": g.num_clips,
            "Coste est.": f"${g.cost_estimated:.3f}" if g.cost_estimated else "—",
            "Coste real": f"${g.cost_actual:.3f}" if g.cost_actual else "—",
            "Drive": "✓" if g.drive_url else "—",
            "Error": (g.error_msg or "")[:60] if g.error_msg else "—",
            "Creado": g.created_at.strftime("%d/%m %H:%M") if g.created_at else "—",
        })

    st.dataframe(rows, use_container_width=True, hide_index=True)

    st.divider()

    # ── Detail view ───────────────────────────────────────────────────────────
    if generations:
        selected_id = st.number_input("Ver detalle de ID:", min_value=1, step=1)
        detail_gen = next((g for g in generations if g.id == selected_id), None)

        if detail_gen:
            with st.expander(f"Detalle generación #{detail_gen.id}", expanded=True):
                col1, col2 = st.columns(2)
                with col1:
                    st.markdown(f"**Status:** `{detail_gen.status}`")
                    st.markdown(f"**Tier:** `{detail_gen.tier}`")
                    st.markdown(f"**Duración:** `{detail_gen.duration_seconds}s`")
                    st.markdown(f"**Resolución:** `{detail_gen.resolution}`")
                    if detail_gen.local_path:
                        st.markdown(f"**Archivo local:** `{detail_gen.local_path}`")
                    if detail_gen.drive_url:
                        st.markdown(f"**Drive:** [{detail_gen.drive_url}]({detail_gen.drive_url})")
                with col2:
                    if detail_gen.voiceover_text:
                        st.markdown("**Locución:**")
                        st.text(detail_gen.voiceover_text)
                    if detail_gen.error_msg:
                        st.error(detail_gen.error_msg)
                if detail_gen.prompt_data:
                    st.markdown("**Datos del script (Gemini):**")
                    st.json(detail_gen.prompt_data)
