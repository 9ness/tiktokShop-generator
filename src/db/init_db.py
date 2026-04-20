"""Create all tables and seed the hooks library."""

import sys
from pathlib import Path

# Allow running as: python -m src.db.init_db
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from src.config import DATA_DIR, DB_URL
from src.db.models import Base, Hook

SEED_HOOKS = [
    # ── curiosidad ────────────────────────────────────────────────────────────
    {
        "category": "curiosidad",
        "template": "Nadie te habla de esto pero este {producto} cambia todo...",
        "language": "es",
    },
    {
        "category": "curiosidad",
        "template": "¿Por qué todo el mundo está comprando este {producto}?",
        "language": "es",
    },
    {
        "category": "curiosidad",
        "template": "El truco que descubrí con este {producto} y no puedo parar de usarlo",
        "language": "es",
    },
    {
        "category": "curiosidad",
        "template": "Llevaba años buscando esto y no sabía que existía...",
        "language": "es",
    },
    # ── urgencia ──────────────────────────────────────────────────────────────
    {
        "category": "urgencia",
        "template": "Solo quedan {n} unidades de este {producto} 🚨",
        "language": "es",
    },
    {
        "category": "urgencia",
        "template": "No sé cuánto tiempo va a estar disponible esto...",
        "language": "es",
    },
    {
        "category": "urgencia",
        "template": "Si lo ves es porque aún quedan — corre antes de que se acabe",
        "language": "es",
    },
    {
        "category": "urgencia",
        "template": "Oferta que termina hoy: este {producto} nunca había estado tan barato",
        "language": "es",
    },
    # ── prueba_social ─────────────────────────────────────────────────────────
    {
        "category": "prueba_social",
        "template": "Miles de personas ya lo usan y ahora entiendo por qué",
        "language": "es",
    },
    {
        "category": "prueba_social",
        "template": "Lo vi en TikTok, lo compré, y fue lo mejor que hice este año",
        "language": "es",
    },
    {
        "category": "prueba_social",
        "template": "Mi {target} me lo recomendó hace semanas y por fin lo probé...",
        "language": "es",
    },
    {
        "category": "prueba_social",
        "template": "Más de {n} reseñas de 5 estrellas y ahora sé por qué",
        "language": "es",
    },
    # ── pov ───────────────────────────────────────────────────────────────────
    {
        "category": "pov",
        "template": "POV: por fin encuentras el {producto} que llevabas buscando",
        "language": "es",
    },
    {
        "category": "pov",
        "template": "POV: tu rutina de {contexto} con este {producto}",
        "language": "es",
    },
    {
        "category": "pov",
        "template": "POV: lo compras sin expectativas y te cambia el día a día",
        "language": "es",
    },
    {
        "category": "pov",
        "template": "POV: descubres este {producto} y ya no puedes vivir sin él",
        "language": "es",
    },
    # ── lista ─────────────────────────────────────────────────────────────────
    {
        "category": "lista",
        "template": "3 razones por las que este {producto} vale cada céntimo",
        "language": "es",
    },
    {
        "category": "lista",
        "template": "5 cosas que no sabías que podías hacer con este {producto}",
        "language": "es",
    },
    {
        "category": "lista",
        "template": "Lo probé 7 días seguidos y esto es lo que pasó",
        "language": "es",
    },
    {
        "category": "lista",
        "template": "Solo necesitas estas 3 cosas para obtener resultados reales",
        "language": "es",
    },
]


def init_db() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    engine = create_engine(DB_URL, echo=False)
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        existing = session.query(Hook).count()
        if existing == 0:
            session.add_all([Hook(**h) for h in SEED_HOOKS])
            session.commit()
            print(f"[OK] Seeded {len(SEED_HOOKS)} hooks")
        else:
            print(f"[OK] DB already has {existing} hooks — skipping seed")

    print(f"[OK] Database ready at {DB_URL}")


if __name__ == "__main__":
    init_db()
