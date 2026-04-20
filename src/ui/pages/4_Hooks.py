"""Hooks library — view, filter, and add hooks."""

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

from src.config import DB_URL, HOOK_CATEGORIES, SUPPORTED_LANGUAGES
from src.db.models import Hook

st.set_page_config(page_title="Hooks", layout="wide")

@st.cache_resource
def get_engine():
    return create_engine(DB_URL)

_engine = get_engine()
st.title("Biblioteca de Hooks")
st.caption("Los hooks son el primer impacto del video. Cuantos más tengas, más variedad puedes probar.")

# ── Filters ────────────────────────────────────────────────────────────────────
col1, col2, col3 = st.columns(3)
filter_lang = col1.selectbox("Idioma", ["Todos"] + SUPPORTED_LANGUAGES)
filter_cat = col2.selectbox("Categoría", ["Todas"] + HOOK_CATEGORIES)
search = col3.text_input("Buscar en template", placeholder="Ej: precio, viral...")

# ── Query ──────────────────────────────────────────────────────────────────────
with Session(_engine) as s:
    q = s.query(Hook)
    if filter_lang != "Todos":
        q = q.filter_by(language=filter_lang)
    if filter_cat != "Todas":
        q = q.filter_by(category=filter_cat)
    hooks = q.order_by(Hook.category, Hook.used_count.desc()).all()

if search:
    hooks = [h for h in hooks if search.lower() in h.template.lower()]

# ── Display ────────────────────────────────────────────────────────────────────
st.markdown(f"**{len(hooks)} hooks** encontrados")

rows = [{
    "ID": h.id,
    "Categoría": h.category,
    "Template": h.template,
    "Idioma": h.language,
    "Usos": h.used_count,
} for h in hooks]

st.dataframe(rows, use_container_width=True, hide_index=True)

st.divider()

# ── Add new hook ───────────────────────────────────────────────────────────────
st.subheader("Añadir hook personalizado")

with st.form("add_hook"):
    col1, col2 = st.columns(2)
    category = col1.selectbox("Categoría", HOOK_CATEGORIES)
    language = col2.selectbox("Idioma", SUPPORTED_LANGUAGES)
    template = st.text_area(
        "Template del hook",
        placeholder='Ej: "POV: encuentras el {producto} que cambió tu rutina"',
        help="Usa {producto}, {n}, {target} como placeholders opcionales",
        height=80,
    )
    submitted = st.form_submit_button("Añadir hook", type="primary")
    if submitted:
        if not template.strip():
            st.error("El template no puede estar vacío")
        else:
            with Session(_engine) as s:
                s.add(Hook(category=category, template=template.strip(), language=language))
                s.commit()
            st.success("Hook añadido correctamente.")
            st.rerun()

with st.expander("Consejos para escribir buenos hooks"):
    st.markdown("""
    - **Curiosidad**: abre una pregunta sin respuesta → el espectador no puede parar
    - **Urgencia**: tiempo o stock limitado → miedo a perderse algo (FOMO)
    - **Prueba social**: menciona comunidad, reviews, o casos reales
    - **POV**: sitúa al espectador como protagonista
    - **Lista**: número concreto → el cerebro quiere completar la lista

    **Placeholders disponibles:**
    - `{producto}` — nombre del producto
    - `{n}` — un número (ej: "3 razones", "5000 personas")
    - `{target}` — audiencia (ej: "tu pareja", "tu jefa")
    - `{contexto}` — situación o lugar (ej: "en casa", "antes de dormir")
    """)
