"""TikTok account management."""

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

from src.config import DB_URL, SUPPORTED_LANGUAGES
from src.db.models import Account, Product, Generation

st.set_page_config(page_title="Cuentas", layout="wide")

@st.cache_resource
def get_engine():
    return create_engine(DB_URL)

_engine = get_engine()
st.title("Cuentas TikTok")

# ── Account list ───────────────────────────────────────────────────────────────
with Session(_engine) as s:
    accounts = s.query(Account).order_by(Account.name).all()
    account_data = [{
        "ID": a.id,
        "Nombre": a.name,
        "Nicho": a.niche or "—",
        "Idioma": a.language,
        "Drive Folder": a.drive_folder_id or "no configurado",
        "Creado": a.created_at.strftime("%d/%m/%Y") if a.created_at else "—",
    } for a in accounts]

if account_data:
    st.dataframe(account_data, use_container_width=True, hide_index=True)
else:
    st.info("No hay cuentas. Crea la primera:")

st.divider()

# ── Create account ─────────────────────────────────────────────────────────────
st.subheader("Nueva cuenta")

with st.form("create_account"):
    col1, col2, col3 = st.columns(3)
    name = col1.text_input("Nombre *", placeholder="Ej: MiTienda_ES")
    niche = col2.text_input("Nicho", placeholder="Ej: skincare, hogar, moda")
    language = col3.selectbox("Idioma *", SUPPORTED_LANGUAGES)

    drive_folder = st.text_input(
        "Google Drive Folder ID (opcional)",
        placeholder="ID de la carpeta en Drive donde subir los videos",
        help="Puedes dejarlo vacío y configurarlo después"
    )

    submitted = st.form_submit_button("Crear cuenta", type="primary")
    if submitted:
        if not name.strip():
            st.error("El nombre es obligatorio")
        else:
            with Session(_engine) as s:
                existing = s.query(Account).filter_by(name=name.strip()).first()
                if existing:
                    st.error(f"Ya existe una cuenta con el nombre '{name}'")
                else:
                    acct = Account(
                        name=name.strip(),
                        niche=niche.strip() or None,
                        language=language,
                        drive_folder_id=drive_folder.strip() or None,
                    )
                    s.add(acct)
                    s.commit()
                    st.success(f"Cuenta '{name}' creada correctamente.")
                    st.rerun()

st.divider()

# ── Account detail ─────────────────────────────────────────────────────────────
if accounts:
    st.subheader("Detalle de cuenta")
    selected_name = st.selectbox("Ver detalle de:", [a.name for a in accounts])

    with Session(_engine) as s:
        acct = s.query(Account).filter_by(name=selected_name).first()
        if acct:
            products = s.query(Product).filter_by(account_id=acct.id).all()
            total_gen = (
                s.query(Generation)
                .join(Product, Generation.product_id == Product.id)
                .filter(Product.account_id == acct.id)
                .count()
            )

    col1, col2, col3 = st.columns(3)
    col1.metric("Productos", len(products))
    col2.metric("Generaciones totales", total_gen)
    col3.metric("Idioma", acct.language)

    if products:
        st.markdown("**Productos:**")
        for p in products:
            st.markdown(f"- `{p.name}`")
