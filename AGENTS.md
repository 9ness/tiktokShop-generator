# AGENTS.md — tiktokShop-generator

> Manual de trabajo para agentes de IA (OpenCode / Claude Code) en este repo.
> Idioma de comunicación con el usuario: **ESPAÑOL**.

---

## Selección de modelo (auto-routing — hazlo ANTES de empezar la tarea)
Este proyecto trabaja con dos PERFILES, no con nombres fijos:
- Perfil PESADO (rol tipo "Opus": el potente) — mejor en ficheros enormes y tareas largas/multi-fichero.
- Perfil DIARIO (rol tipo "Sonnet": rápido y barato) — el de por defecto para tareas normales.

| Perfil | Modelo |
|---|---|
| PESADO | el modelo potente del usuario (él sabe cuál cargar) |
| DIARIO | el modelo rápido/barato del usuario (él sabe cuál cargar) |

Al recibir una tarea, clasifícala y avisa en UNA línea. Es PESADA si cumple CUALQUIERA:
- Localizar/modificar detalles en un fichero muy grande (> ~2000 líneas) o varios grandes.
- El cambio toca MÁS de ~3-4 ficheros o muchos call-sites.
- Tarea multi-paso larga (migración, barrido) de muchos turnos.
- Perder el hilo entre pasos tendría coste alto.
Si no, es LIGERA. Si es PESADA: di "Esta tarea es PESADA (motivo: …), usa el perfil PESADO
(ver tabla); si no lo tienes cargado, cámbialo antes de seguir." Si es LIGERA: procede sin avisar.
En ficheros de miles de líneas, si concluyes que algo "no existe", haz grep del nombre exacto antes de afirmarlo.

**Ficheros que casi siempre disparan PESADO aquí:** hoy **ninguno** — el repo entero son
~1.650 líneas de Python y el fichero más grande es `src/ui/pages/1_Generar.py` (~640 líneas).
Lo que SÍ dispara PESADO aquí es el criterio multi-fichero: implementar la Fase 2 (pipeline
completo) toca `src/pipeline/`, `src/config.py`, la página del wizard y los modelos de DB a la vez.
Revisa este apartado cuando `src/pipeline/` deje de estar vacío.

---

## 1. Resumen del proyecto

Herramienta **local** (sin deploy, sin servidor) que genera vídeos cortos verticales
(10-20 s, 9:16) para TikTok Shop a partir de fotos de producto. La UI es una app
Streamlit multipágina: un wizard de 7 pasos (Fotos → Análisis IA → Audiencias → Hooks →
Configuración → Resumen → Generando) más páginas de Voces, Cuentas, Hooks e Histórico.
Gemini 2.5 Flash analiza las fotos (visión multimodal) y redacta el guion; fal.ai genera
los clips image-to-video según el *tier* elegido; Minimax hace el TTS; faster-whisper
transcribe los captions y FFmpeg compone el MP4 final, que se sube a Google Drive.
El estado (cuentas, productos, voces, hooks, generaciones y costes) vive en un SQLite
local `data/app.db`. **Estado real: la Fase 1 está completa** (estructura + DB + UI); el
pipeline de generación (Fase 2) **todavía no existe** — `src/pipeline/` está vacío y el
paso 7 del wizard solo muestra un aviso informativo. Lo único que hoy llama a una API de
verdad desde la UI es el análisis de fotos con Gemini; el end-to-end solo se puede validar
desde `notebooks/phase0_test.ipynb`.

**Stack:** Python 3.11+ · Streamlit 1.45 · SQLAlchemy 2.0 (ORM declarativo tipado) +
SQLite · google-genai (Gemini 2.5 Flash) · fal-client (Seedance / WAN / Veo 3.1) ·
Minimax TTS (`speech-2.8-turbo`, vía HTTP REST) · faster-whisper · FFmpeg (por CLI) ·
Pillow · pydub · loguru · tenacity · httpx · google-api-python-client (Drive OAuth) ·
Jupyter. Sin CI, sin Docker, sin tests.

---

## 2. Comandos reales

Todos desde la **raíz del repo**, con el venv activo.

### Setup

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env               # Windows: copy .env.example .env  → rellena las keys
python -m src.db.init_db           # crea data/app.db + 20 hooks semilla (idempotente)
```

Requiere **FFmpeg en el PATH** (`ffmpeg -version`).

### Arrancar la app

```bash
python -m streamlit run src/ui/app.py    # http://localhost:8501
```

> Usa SIEMPRE `python -m streamlit`, nunca `streamlit` a secas: la app depende de que la
> raíz del repo esté en `sys.path` para que los imports `from src...` resuelvan.

### Validar el pipeline sin UI

```bash
jupyter notebook notebooks/phase0_test.ipynb
```
Es la única prueba end-to-end (Gemini → fal.ai → Minimax → FFmpeg). Consume APIs reales
y **cuesta dinero**. Sus inputs están hardcodeados y espera fotos en `notebooks/test_assets/`
(la carpeta está versionada vacía con un `.gitkeep`).

### Build / test / lint

**No existen.** No hay `pytest`, ni suite automatizada, ni linter/formateador configurado
(nada de black/ruff/flake8), ni GitHub Actions, ni Dockerfile, ni Makefile, ni
`pyproject.toml`. No hay build: la app se ejecuta desde el código fuente.
PENDIENTE: confirmar si se quiere añadir tests y linter.

### Mantenimiento

```bash
python -m src.db.init_db     # reinicializar / migrar tablas (ver Gotcha 4)
rm -rf temp/*                # limpiar intermedios
tail -f logs/app.log         # Mac/Linux
```

---

## 3. Arquitectura y directorios clave

```
src/
  config.py              # FUENTE DE VERDAD: paths, TIERS, modelos, dims de vídeo, retries, Drive
  db/
    models.py            # ORM SQLAlchemy 2.0: Account, Product, Voice, Hook, Generation
    init_db.py           # create_all + seed de 20 hooks ES (ejecutable: python -m src.db.init_db)
  pipeline/              # VACÍO — aquí va la Fase 2 (fal.ai + Minimax + Whisper + FFmpeg + Drive)
  ui/
    app.py               # entry point Streamlit: banner de keys, métricas, últimas generaciones
    components.py        # step_header() + cost_breakdown() compartidos
    pages/
      1_Generar.py       # wizard de 7 pasos (~640 líneas) — el fichero más grande del repo
      2_Voces.py         # librería de voces; clonar = pendiente Fase 2
      3_Cuentas.py       # CRUD de cuentas TikTok
      4_Hooks.py         # CRUD de la librería de hooks
      5_Historico.py     # histórico de generaciones con filtros
  utils/files.py         # make_temp_path, clean_temp, image_to_data_uri, download_to_temp, copy_to_outputs
data/
  app.db                 # SQLite local — NO en git, cada PC el suyo
  music_stock/           # MP3s de fondo del usuario — si está vacío, vídeos sin música
outputs/                 # MP4 finales (ignorados por git)
temp/                    # intermedios (no versionado; lo crea el código en runtime)
logs/                    # app.log
notebooks/phase0_test.ipynb   # validación del pipeline sin UI
```

**Fuente de verdad de datos:** SQLite `data/app.db` (`DB_URL` en `src/config.py`).
Es **local por PC y no se sincroniza por git** — el repo solo lleva el esquema.

**Tiers de generación** (`src/config.py:TIERS`) — cada uno mapea a un endpoint de fal.ai:

| Tier | Uso | Endpoint fal.ai | $/s | Multi-ref |
|---|---|---|---|---|
| `test` | Test / Validación | `fal-ai/wan-i2v` | 0.018 | no |
| `budget` | Diario sin ventas | `…/seedance/v1.5/pro/image-to-video` | 0.026 | sí |
| `balanced` (default) | Producto con tracción | `…/seedance-2.0/fast/image-to-video` | 0.10 | sí |
| `premium` | Hero ad (1080p) | `fal-ai/veo3.1/fast/image-to-video` | 0.10 | no |

---

## 4. Convenciones

- **Código:** identificadores, docstrings y comentarios en **inglés**; todo el texto de la
  UI y los prompts de IA, en **español**. Mantén esa separación.
- **Tipado:** SQLAlchemy 2.0 estilo declarativo moderno (`DeclarativeBase`, `Mapped[...]`,
  `mapped_column`). Nada de la API legacy `Column(...)`. Sintaxis de tipos 3.10+
  (`str | None`, `list[str]`, `dict[str, Any]`).
- **Constantes:** NUNCA hardcodees paths, modelos, precios ni dimensiones en la UI o el
  pipeline — todo sale de `src/config.py`. (Hoy `1_Generar.py:_run_gemini_analysis` y
  `components.py:cost_breakdown` violan esto; ver Gotcha 6.)
- **Imports:** stdlib → terceros → `src.*`. Excepción obligada: cada entry point
  (`app.py`, cada `pages/*.py`, el notebook) empieza con el bloque `sys.path.insert` +
  `load_dotenv(_ROOT / ".env")` ANTES de cualquier import de `src.*` — no lo muevas ni lo
  "limpies".
- **Estados de `Generation.status`:** `pending` | `generating` | `done` | `failed`
  (minúsculas, en inglés). La presentación en español es solo de UI.
- **Commits:** Conventional Commits, tipo en inglés y descripción en español, **sin scope**.
  Historial real: `feat: Fase 1 — estructura base, DB, UI Streamlit completa`,
  `chore: rename app title to Tiktok Shop Gen, update README setup steps`.
  Nota: solo hay 2 commits, la convención es una inferencia razonable, no una ley.
- **Rama por defecto:** `main`. Remote: `origin` → `github.com/9ness/tiktokShop-generator`.
  Repo personal, sin PRs ni CI: los commits van directos a `main`.
- **Formato:** sin formateador. Sigue el estilo existente: 4 espacios, líneas ~90 cols,
  separadores de sección `# ── Nombre ────…`.

---

## 5. Gotchas / cosas no obvias

1. **Arranca siempre con `python -m streamlit run src/ui/app.py`.** Con `streamlit run …`
   la raíz no entra en `sys.path` y los imports `from src...` revientan.
2. **Streamlit lo re-ejecuta TODO en cada interacción.** Cualquier cosa cara (engine de DB,
   modelo de Whisper, clientes de API) va detrás de `@st.cache_resource`, como
   `get_engine()`. El estado del wizard vive en `st.session_state` con el prefijo `gen_*`
   e inicializado desde el dict `_DEFAULTS` de `1_Generar.py` — si añades un paso o un
   campo, decláralo ahí o petará con `KeyError` al refrescar.
3. **`get_engine()` llama a `init_db()`**, así que la app se auto-inicializa la DB. No
   asumas que `python -m src.db.init_db` ya se corrió; tampoco lo dupliques.
4. **`init_db` solo hace `create_all`: no hay migraciones** (nada de Alembic). Si cambias
   `src/db/models.py`, las DBs existentes NO se actualizan solas — las columnas nuevas no
   aparecen y falla en runtime. Hoy la única salida es borrar `data/app.db` y perder los
   datos. Avisa al usuario ANTES de tocar un modelo y pregúntale si quiere migración.
5. **`src/pipeline/` está vacío a propósito** (Fase 2 pendiente). El paso 7 del wizard es
   un placeholder informativo y "Clonar voz" en la página Voces tampoco existe. El código
   de referencia que sí funciona está en `notebooks/phase0_test.ipynb` — pórtalo desde ahí,
   no lo reinventes.
6. **El coste está duplicado y a medio calibrar.** `components.py:cost_breakdown` hardcodea
   `tts_chars = 420` y la tarifa TTS `0.000014` en vez de leerlos de `config.py`, e ignora
   el coste de Whisper y del render. Y `_run_gemini_analysis` hardcodea
   `model="gemini-2.5-flash"` en lugar de usar `config.GEMINI_MODEL`. Si tocas precios o
   modelos, arregla la fuente única en `config.py`. PENDIENTE: confirmar la tarifa TTS
   real de Minimax.
7. **`clean_temp()` peta si `temp/` no existe** (`TEMP_DIR.iterdir()` sin `mkdir` previo);
   solo `make_temp_path()` crea el directorio. `temp/` está en `.gitignore` y no existe en
   un clon nuevo.
8. **`tenacity`, `loguru`, `pydub`, `faster-whisper`, `fal-client` y las libs de Drive
   están en `requirements.txt` pero todavía NO se usan en `src/`.** Son para la Fase 2; no
   las quites pensando que sobran.
9. **Las 4 keys de `.env` son opcionales para navegar**: la app arranca y muestra un banner
   amarillo si faltan; el wizard y la estimación de coste funcionan sin ellas. Solo el
   botón "Generar ahora" se deshabilita.
10. **`MINIMAX_VOICE_ID` es un huevo/gallina**: `.env.example` la pide, pero se obtiene
    clonando una voz desde la página Voces… que es Fase 2. PENDIENTE: confirmar el flujo.
11. **Los endpoints de Minimax apuntan a `api.minimax.io`** (global), no a `.chat` ni al
    dominio chino. Ojo si copias snippets de otro proyecto.
12. **Google Drive necesita `credentials.json`** (OAuth de escritorio) en la raíz; el
    `token.json` se genera en el primer login. Ambos están fuera de git — hay un
    `credentials.json.example` de referencia.
13. **`data/app.db` y `outputs/` son locales por PC.** El README documenta sincronizar
    entre PCs con `git pull`, pero la DB y los vídeos nunca viajan: cada PC tiene su
    historial y sus costes.
14. **El README manda `git add .`** en su sección de sincronización. Como agente, no lo
    hagas (ver §6) — está pensado para el usuario a mano.

---

## 6. Reglas de trabajo

- **Git:** el agente NO commitea ni pushea salvo petición explícita del usuario.
  Cuando se autorice: `git add <fichero concreto>`, nunca `git add .` (aunque el README
  lo sugiera). Prohibido: force-push, reescribir historial, crear/borrar ramas o tags.
- **NO tocar sin permiso:** `src/db/models.py` (rompe las DBs existentes, no hay
  migraciones — ver Gotcha 4), los precios y endpoints de `TIERS` en `src/config.py`
  (dinero real por segundo generado), y `.gitignore` (protege `.env`, `credentials.json`
  y `data/app.db`).
- **Cuidado con el gasto:** fal.ai, Gemini y Minimax se pagan por uso. No ejecutes el
  notebook, el paso 7 del wizard ni ninguna llamada real "para probar" sin permiso
  explícito. Para depurar, mockea. El tier `test` (`$0.018/s`) es el barato — úsalo si
  hace falta una llamada real.
- **Secretos:** nunca los imprimas, comitees ni los muevas fuera de `.env`. Claves en
  juego: `GOOGLE_AI_API_KEY`, `FAL_KEY`, `MINIMAX_API_KEY`, `MINIMAX_VOICE_ID`, más
  `credentials.json` / `token.json` de Drive. Al añadir una variable nueva, documéntala
  en `.env.example` con un valor placeholder — jamás con el valor real.
- **Antes de una escritura crítica**, párate y razona: *"¿esto rompe la DB local del
  usuario o dispara gasto en una API?"*.
- **Ante cualquier duda, pregunta.** No inventes rutas, endpoints, tarifas ni comandos.
- **Mantén un LEARNINGS.md con 1 línea por bug/aprendizaje resuelto.**
