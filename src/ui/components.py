"""Shared UI components used across pages."""

from __future__ import annotations

import streamlit as st

from src.config import TIERS


STEP_NAMES = [
    "Fotos",
    "Análisis IA",
    "Audiencias",
    "Hooks",
    "Configuración",
    "Resumen",
    "Generando",
]


def step_header(current: int) -> None:
    """Renders a horizontal step progress bar."""
    total = len(STEP_NAMES)
    progress = (current - 1) / (total - 1) if total > 1 else 1.0
    st.progress(progress)

    cols = st.columns(total)
    for i, (col, name) in enumerate(zip(cols, STEP_NAMES), start=1):
        with col:
            if i < current:
                st.markdown(f"<center><small>✓ {name}</small></center>", unsafe_allow_html=True)
            elif i == current:
                st.markdown(f"<center><b>→ {name}</b></center>", unsafe_allow_html=True)
            else:
                st.markdown(f"<center><small style='color:gray'>{i}. {name}</small></center>", unsafe_allow_html=True)
    st.write("")


def cost_breakdown(tier: str, duration: int, variants: int) -> None:
    """Renders a cost estimate box."""
    cfg = TIERS[tier]
    video_cost = duration * cfg["cost_per_second"]
    tts_chars = 420  # ~70 words × 6 chars
    tts_cost = tts_chars * 0.000014
    per_video = video_cost + tts_cost
    total = per_video * variants

    with st.container(border=True):
        st.markdown("**Estimación de coste**")
        st.markdown(f"Tier: `{cfg['name']}`")
        st.markdown(f"Video: {duration}s × ${cfg['cost_per_second']}/s = **${video_cost:.3f}**")
        st.markdown(f"TTS ~{tts_chars} chars: ~**${tts_cost:.4f}**")
        st.divider()
        col1, col2 = st.columns(2)
        col1.metric("Por video", f"${per_video:.3f}")
        col2.metric(
            f"Total × {variants}",
            f"${total:.3f}",
            delta=f"{variants} video{'s' if variants > 1 else ''}",
        )
