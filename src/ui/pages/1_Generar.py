"""Step-by-step wizard to generate a TikTok video."""

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent.parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from dotenv import load_dotenv
load_dotenv(_ROOT / ".env")

import json
import os
import textwrap

import streamlit as st
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from src.config import (
    DB_URL, TIERS, DEFAULT_TIER, ALLOWED_DURATIONS, DEFAULT_DURATION,
    SUPPORTED_LANGUAGES, DEFAULT_LANGUAGE, HOOK_CATEGORIES,
)
from src.db.models import Account, Hook, Voice, Product, Generation
from src.ui.components import step_header, cost_breakdown

st.set_page_config(page_title="Generar video", layout="wide")

# ── DB ─────────────────────────────────────────────────────────────────────────

@st.cache_resource
def get_engine():
    from src.db.init_db import init_db
    init_db()
    return create_engine(DB_URL)

_engine = get_engine()

# ── Session state defaults ─────────────────────────────────────────────────────

_DEFAULTS: dict = {
    "gen_step": 1,
    "gen_photos": [],
    "gen_account_id": None,
    "gen_product_name": "",
    "gen_analysis": None,
    "gen_audiences": [],
    "gen_selected_hook_ids": [],
    "gen_tier": DEFAULT_TIER,
    "gen_language": DEFAULT_LANGUAGE,
    "gen_voice_id": None,
    "gen_duration": DEFAULT_DURATION,
    "gen_variants": 1,
    "gen_script": None,
}

for k, v in _DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ── Helpers ────────────────────────────────────────────────────────────────────

def _get_accounts() -> list[Account]:
    with Session(_engine) as s:
        return s.query(Account).order_by(Account.name).all()

def _get_voices() -> list[Voice]:
    with Session(_engine) as s:
        return s.query(Voice).order_by(Voice.name).all()

def _get_hooks(language: str) -> list[Hook]:
    with Session(_engine) as s:
        return s.query(Hook).filter_by(language=language).order_by(Hook.category, Hook.id).all()

def _create_account(name: str, language: str) -> Account:
    with Session(_engine) as s:
        acct = Account(name=name, language=language)
        s.add(acct)
        s.commit()
        s.refresh(acct)
        return acct

def _has_key(name: str) -> bool:
    return bool(os.getenv(name, "").strip())


# ══════════════════════════════════════════════════════════════════════════════
# STEP RENDERERS
# Each returns True when the step has enough data to proceed.
# ══════════════════════════════════════════════════════════════════════════════

def render_step1() -> bool:
    st.subheader("Sube las fotos del producto")
    st.caption("Entre 1 y 5 fotos. Mejor calidad = mejor video generado.")

    uploaded = st.file_uploader(
        "Arrastra aquí o haz clic para seleccionar",
        type=["jpg", "jpeg", "png", "webp"],
        accept_multiple_files=True,
        label_visibility="collapsed",
    )

    if uploaded:
        if len(uploaded) > 5:
            st.warning("Máximo 5 fotos. Solo se usarán las primeras 5.")
            uploaded = uploaded[:5]

        cols = st.columns(min(len(uploaded), 5))
        for col, photo in zip(cols, uploaded):
            with col:
                st.image(photo, use_container_width=True)
                st.caption(photo.name)

        st.session_state["gen_photos"] = uploaded
    else:
        st.session_state["gen_photos"] = []

    st.divider()
    st.subheader("Cuenta TikTok")

    accounts = _get_accounts()
    account_id = None

    if accounts:
        options = {a.name: a.id for a in accounts}
        options["+ Nueva cuenta"] = -1
        choice = st.selectbox("Selecciona una cuenta", list(options.keys()))

        if options[choice] == -1:
            with st.form("new_account_form"):
                col1, col2, col3 = st.columns([2, 1, 1])
                new_name = col1.text_input("Nombre")
                new_lang = col2.selectbox("Idioma", SUPPORTED_LANGUAGES)
                submitted = col3.form_submit_button("Crear", use_container_width=True)
                if submitted and new_name.strip():
                    _create_account(new_name.strip(), new_lang)
                    st.rerun()
        else:
            account_id = options[choice]
    else:
        st.info("No hay cuentas. Crea la primera:")
        with st.form("first_account_form"):
            col1, col2, col3 = st.columns([2, 1, 1])
            new_name = col1.text_input("Nombre de la cuenta")
            new_lang = col2.selectbox("Idioma", SUPPORTED_LANGUAGES)
            submitted = col3.form_submit_button("Crear", use_container_width=True)
            if submitted and new_name.strip():
                _create_account(new_name.strip(), new_lang)
                st.rerun()

    st.session_state["gen_account_id"] = account_id

    st.divider()
    st.subheader("Nombre del producto")
    st.session_state["gen_product_name"] = st.text_input(
        "Nombre del producto",
        value=st.session_state["gen_product_name"],
        placeholder="Ej: Sérum vitamina C 30ml",
        label_visibility="collapsed",
    )

    # ── Validation feedback ────────────────────────────────────────────────────
    ok_photos = bool(st.session_state["gen_photos"])
    ok_account = bool(st.session_state["gen_account_id"])
    ok_name = bool(st.session_state["gen_product_name"].strip())

    if not ok_photos:
        st.caption("← Sube al menos 1 foto")
    if not ok_account:
        st.caption("← Selecciona o crea una cuenta")
    if not ok_name:
        st.caption("← Escribe el nombre del producto")

    return ok_photos and ok_account and ok_name


def render_step2() -> bool:
    st.subheader("Análisis IA del producto")

    if not _has_key("GOOGLE_AI_API_KEY"):
        st.warning(
            "**GOOGLE_AI_API_KEY** no configurada. "
            "Rellena los campos manualmente o añade la key al `.env` y recarga.",
            icon="⚠️",
        )
        return _render_manual_analysis()

    # ── Auto-analyze on first entry ────────────────────────────────────────────
    if st.session_state["gen_analysis"] is None:
        if st.button("Analizar fotos con Gemini", type="primary"):
            with st.spinner("Analizando con Gemini 2.5 Flash..."):
                try:
                    analysis = _run_gemini_analysis()
                    st.session_state["gen_analysis"] = analysis
                    st.rerun()
                except Exception as exc:
                    st.error(f"Error al analizar: {exc}")
                    return False
        st.caption("O rellena manualmente:")
        return _render_manual_analysis()

    analysis = st.session_state["gen_analysis"]
    st.success("Análisis completado. Edita si algo no es correcto.")
    return _render_editable_analysis(analysis)


def _run_gemini_analysis() -> dict:
    from google import genai
    from google.genai import types
    from PIL import Image

    client = genai.Client(api_key=os.environ["GOOGLE_AI_API_KEY"])
    photos = st.session_state["gen_photos"]
    images = [Image.open(p) for p in photos]

    prompt = textwrap.dedent("""
        Eres experto en e-commerce y TikTok Shop.
        Analiza estas fotos y devuelve ÚNICAMENTE JSON válido:
        {
          "producto": "nombre descriptivo",
          "categoria": "categoria principal",
          "materiales": ["material1"],
          "usos": ["uso1", "uso2"],
          "target_sugeridos": ["audiencia1","audiencia2","audiencia3","audiencia4","audiencia5"]
        }
    """).strip()

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=[prompt, *images],
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    return json.loads(response.text)


def _render_editable_analysis(analysis: dict) -> bool:
    col1, col2 = st.columns(2)
    with col1:
        analysis["producto"] = st.text_input("Producto detectado", value=analysis.get("producto", ""))
        analysis["categoria"] = st.text_input("Categoría", value=analysis.get("categoria", ""))
    with col2:
        mats = ", ".join(analysis.get("materiales", []))
        mats_edit = st.text_input("Materiales (separados por coma)", value=mats)
        analysis["materiales"] = [m.strip() for m in mats_edit.split(",") if m.strip()]

        usos = ", ".join(analysis.get("usos", []))
        usos_edit = st.text_input("Usos (separados por coma)", value=usos)
        analysis["usos"] = [u.strip() for u in usos_edit.split(",") if u.strip()]

    st.markdown("**Audiencias sugeridas por la IA** (las verás en el paso siguiente):")
    for t in analysis.get("target_sugeridos", []):
        st.markdown(f"- {t}")

    st.session_state["gen_analysis"] = analysis

    if st.button("Repetir análisis", type="secondary"):
        st.session_state["gen_analysis"] = None
        st.rerun()

    return bool(analysis.get("producto"))


def _render_manual_analysis() -> bool:
    analysis = st.session_state["gen_analysis"] or {}

    col1, col2 = st.columns(2)
    with col1:
        analysis["producto"] = st.text_input(
            "Nombre / descripción del producto", value=analysis.get("producto", ""),
            placeholder="Ej: Sérum vitamina C antiedad"
        )
        analysis["categoria"] = st.text_input(
            "Categoría", value=analysis.get("categoria", ""),
            placeholder="Ej: Skincare"
        )
    with col2:
        mats = ", ".join(analysis.get("materiales", []))
        mats_edit = st.text_input(
            "Materiales (separados por coma)", value=mats,
            placeholder="Ej: vitamina C, ácido hialurónico"
        )
        analysis["materiales"] = [m.strip() for m in mats_edit.split(",") if m.strip()]

        usos = ", ".join(analysis.get("usos", []))
        usos_edit = st.text_input(
            "Usos (separados por coma)", value=usos,
            placeholder="Ej: hidratación, antiedad"
        )
        analysis["usos"] = [u.strip() for u in usos_edit.split(",") if u.strip()]

    raw = analysis.get("target_sugeridos_raw", "")
    raw_edit = st.text_area(
        "Audiencias objetivo (una por línea)",
        value=raw,
        placeholder="Mujeres 25-40 con rutina skincare\nPersonas con piel seca\n...",
        height=120,
    )
    analysis["target_sugeridos"] = [l.strip() for l in raw_edit.splitlines() if l.strip()]
    analysis["target_sugeridos_raw"] = raw_edit

    st.session_state["gen_analysis"] = analysis
    return bool(analysis.get("producto"))


def render_step3() -> bool:
    st.subheader("¿A quién va dirigido este video?")
    st.caption("Selecciona 1 o más audiencias. Puedes añadir una personalizada.")

    analysis = st.session_state.get("gen_analysis") or {}
    suggestions = analysis.get("target_sugeridos", [])

    if not suggestions:
        suggestions = [
            "Mujeres 25-40 interesadas en cuidado personal",
            "Personas que buscan productos de calidad",
            "Compradores habituales de TikTok Shop",
        ]

    selected = st.multiselect(
        "Audiencias",
        options=suggestions,
        default=st.session_state["gen_audiences"] if st.session_state["gen_audiences"] else [],
        label_visibility="collapsed",
    )

    st.markdown("**Audiencia personalizada:**")
    col1, col2 = st.columns([4, 1])
    custom = col1.text_input("Describe otra audiencia", label_visibility="collapsed",
                             placeholder="Ej: Hombres 30-50 que practican deporte")
    if col2.button("Añadir", use_container_width=True) and custom.strip():
        if custom.strip() not in suggestions:
            suggestions.append(custom.strip())
        if custom.strip() not in selected:
            selected.append(custom.strip())
        st.rerun()

    st.session_state["gen_audiences"] = selected

    if not selected:
        st.caption("Selecciona al menos 1 audiencia para continuar")

    return bool(selected)


def render_step4() -> bool:
    st.subheader("Elige los hooks para el video")
    st.caption("Los hooks son el primer segundo del video — los más importantes. Selecciona 1 a 5.")

    lang = st.session_state.get("gen_language", DEFAULT_LANGUAGE)
    hooks = _get_hooks(lang)

    if not hooks:
        st.warning("No hay hooks en la biblioteca para el idioma seleccionado. Cambia el idioma en el paso 5 o añade hooks en la página Hooks.")
        return False

    # Group by category for display
    by_cat: dict[str, list[Hook]] = {}
    for h in hooks:
        by_cat.setdefault(h.category, []).append(h)

    # Build flat list of options for multiselect
    hook_options = {f"[{h.category}] {h.template}": h.id for h in hooks}

    # Pre-select previously chosen hooks
    prev_ids = set(st.session_state["gen_selected_hook_ids"])
    prev_labels = [label for label, hid in hook_options.items() if hid in prev_ids]

    selected_labels = st.multiselect(
        "Hooks seleccionados (1-5)",
        options=list(hook_options.keys()),
        default=prev_labels,
        max_selections=5,
        label_visibility="collapsed",
    )

    st.session_state["gen_selected_hook_ids"] = [hook_options[l] for l in selected_labels]

    # Category filter helper
    with st.expander("Ver hooks por categoría"):
        for cat, cat_hooks in by_cat.items():
            st.markdown(f"**{cat.replace('_', ' ').title()}**")
            for h in cat_hooks:
                st.markdown(f"- `{h.template}`")

    if not selected_labels:
        st.caption("Selecciona al menos 1 hook")

    return bool(selected_labels)


def render_step5() -> bool:
    st.subheader("Configuración de generación")

    col_left, col_right = st.columns([3, 2])

    with col_left:
        # ── Tier ──────────────────────────────────────────────────────────────
        tier_labels = {
            k: f"{v['name']} — ${v['cost_per_second']}/s · {v['resolution']}"
            for k, v in TIERS.items()
        }
        tier = st.selectbox(
            "Tier de generación",
            options=list(tier_labels.keys()),
            format_func=lambda k: tier_labels[k],
            index=list(TIERS.keys()).index(st.session_state["gen_tier"]),
            help="Afecta calidad, coste y tiempo de generación",
        )
        st.session_state["gen_tier"] = tier

        # ── Language ──────────────────────────────────────────────────────────
        lang_map = {"es": "Español", "en": "English", "pt": "Português"}
        lang = st.selectbox(
            "Idioma del video",
            options=SUPPORTED_LANGUAGES,
            format_func=lambda l: lang_map[l],
            index=SUPPORTED_LANGUAGES.index(st.session_state["gen_language"]),
        )
        st.session_state["gen_language"] = lang

        # ── Voice ─────────────────────────────────────────────────────────────
        voices = _get_voices()
        if voices:
            voice_options = {v.name: v.id for v in voices}
            voice_options["Sin voz (solo música)"] = None
            voice_choice = st.selectbox(
                "Voz para locución",
                list(voice_options.keys()),
            )
            st.session_state["gen_voice_id"] = voice_options[voice_choice]
        else:
            st.info("No hay voces clonadas. Ve a **Voces** para clonar una, o el video se generará sin locución.")
            st.session_state["gen_voice_id"] = None

        # ── Duration ──────────────────────────────────────────────────────────
        duration = st.select_slider(
            "Duración del video",
            options=ALLOWED_DURATIONS,
            value=st.session_state["gen_duration"],
            format_func=lambda v: f"{v} segundos",
        )
        st.session_state["gen_duration"] = duration

        # ── Variants ──────────────────────────────────────────────────────────
        variants = st.number_input(
            "Número de variantes",
            min_value=1, max_value=10,
            value=st.session_state["gen_variants"],
            help="Cuántos videos diferentes generar con los mismos inputs",
        )
        st.session_state["gen_variants"] = variants

    with col_right:
        st.markdown("&nbsp;")
        cost_breakdown(tier, duration, int(variants))

        tier_cfg = TIERS[tier]
        st.markdown("")
        with st.container(border=True):
            st.markdown(f"**Endpoint fal.ai:** `{tier_cfg['fal_endpoint']}`")
            st.markdown(f"**Resolución:** `{tier_cfg['resolution']}`")
            st.markdown(f"**Multi-referencia:** {'Sí' if tier_cfg['supports_multi_ref'] else 'No'}")

    return True


def render_step6() -> bool:
    st.subheader("Resumen y confirmación")

    analysis = st.session_state.get("gen_analysis") or {}
    tier = st.session_state["gen_tier"]
    duration = st.session_state["gen_duration"]
    variants = st.session_state["gen_variants"]
    language = st.session_state["gen_language"]
    n_photos = len(st.session_state.get("gen_photos", []))

    with Session(_engine) as s:
        hook_ids = st.session_state["gen_selected_hook_ids"]
        hooks = s.query(Hook).filter(Hook.id.in_(hook_ids)).all()
        hook_templates = [h.template for h in hooks]

        voice_id = st.session_state.get("gen_voice_id")
        voice_name = "Sin voz"
        if voice_id:
            v = s.query(Voice).filter_by(id=voice_id).first()
            voice_name = v.name if v else "Sin voz"

        acct_id = st.session_state.get("gen_account_id")
        acct_name = "—"
        if acct_id:
            a = s.query(Account).filter_by(id=acct_id).first()
            acct_name = a.name if a else "—"

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("**Producto**")
        st.markdown(f"- Nombre: `{st.session_state['gen_product_name']}`")
        st.markdown(f"- Cuenta: `{acct_name}`")
        st.markdown(f"- Fotos: `{n_photos}`")
        st.markdown(f"- Producto detectado: `{analysis.get('producto', '—')}`")
        st.markdown(f"- Categoría: `{analysis.get('categoria', '—')}`")

        st.markdown("**Audiencias:**")
        for a in st.session_state.get("gen_audiences", []):
            st.markdown(f"  - {a}")

    with col2:
        st.markdown("**Generación**")
        st.markdown(f"- Tier: `{TIERS[tier]['name']}`")
        st.markdown(f"- Duración: `{duration}s`")
        st.markdown(f"- Idioma: `{language}`")
        st.markdown(f"- Voz: `{voice_name}`")
        st.markdown(f"- Variantes: `{variants}`")

        st.markdown("**Hooks seleccionados:**")
        for t in hook_templates:
            st.markdown(f"  - {t}")

    st.divider()
    cost_breakdown(tier, duration, variants)

    st.divider()

    # ── Missing keys warning before generate ──────────────────────────────────
    needed = []
    if not _has_key("GOOGLE_AI_API_KEY"):
        needed.append("GOOGLE_AI_API_KEY (Gemini)")
    if not _has_key("FAL_KEY"):
        needed.append("FAL_KEY (fal.ai)")
    if not _has_key("MINIMAX_API_KEY") and st.session_state.get("gen_voice_id"):
        needed.append("MINIMAX_API_KEY (TTS)")

    if needed:
        st.warning(f"Faltan estas keys para generar: **{', '.join(needed)}**")

    if st.button("Generar ahora", type="primary", use_container_width=True, disabled=bool(needed)):
        st.session_state["gen_step"] = 7
        st.rerun()

    return True


def render_step7() -> bool:
    st.subheader("Generando tu video...")

    st.info(
        "El pipeline completo (fal.ai + Minimax + FFmpeg) se implementa en la **Fase 2**. "
        "Por ahora puedes validar el pipeline desde el notebook `notebooks/phase0_test.ipynb`.",
        icon="🔧",
    )

    st.markdown("**Pasos que se ejecutarán:**")
    steps_info = [
        ("Analizar fotos", "Gemini 2.5 Flash — visión multimodal"),
        ("Generar guión", "Gemini 2.5 Flash — hook + locución + prompts"),
        ("Generar clips de video", "fal.ai — image-to-video (paralelo)"),
        ("Generar voz", "Minimax speech-2.8-turbo"),
        ("Transcribir captions", "Whisper local (faster-whisper)"),
        ("Componer video final", "FFmpeg — 1080x1920, 30fps, h264+aac"),
        ("Subir a Google Drive", "Google Drive API"),
    ]

    for title, detail in steps_info:
        with st.container(border=True):
            col1, col2 = st.columns([2, 3])
            col1.markdown(f"**{title}**")
            col2.caption(detail)

    st.divider()
    if st.button("← Volver al resumen"):
        st.session_state["gen_step"] = 6
        st.rerun()

    return True


# ══════════════════════════════════════════════════════════════════════════════
# MAIN RENDER LOOP
# ══════════════════════════════════════════════════════════════════════════════

st.title("Generar video")

step = st.session_state["gen_step"]
step_header(step)
st.divider()

RENDERERS = {
    1: render_step1,
    2: render_step2,
    3: render_step3,
    4: render_step4,
    5: render_step5,
    6: render_step6,
    7: render_step7,
}

valid = RENDERERS[step]()

# ── Navigation buttons (not shown on step 6 and 7 where the CTA is inline) ──
if step not in (6, 7):
    st.divider()
    col_prev, col_spacer, col_next = st.columns([1, 3, 1])

    with col_prev:
        if step > 1:
            if st.button("← Anterior", use_container_width=True):
                st.session_state["gen_step"] = step - 1
                st.rerun()

    with col_next:
        if step < 6:
            if st.button(
                "Siguiente →",
                type="primary",
                use_container_width=True,
                disabled=not valid,
            ):
                st.session_state["gen_step"] = step + 1
                st.rerun()

# ── Reset button in sidebar ────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("---")
    if st.button("Empezar de nuevo", use_container_width=True):
        for k in list(_DEFAULTS.keys()):
            st.session_state[k] = _DEFAULTS[k]
        st.rerun()

    # Live cost preview in sidebar from step 5 onwards
    if step >= 5:
        st.markdown("---")
        cost_breakdown(
            st.session_state["gen_tier"],
            st.session_state["gen_duration"],
            st.session_state["gen_variants"],
        )
