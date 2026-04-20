# TikTok Shop — Video Generator

Herramienta local para generar videos cortos (10-20s, 9:16) para TikTok Shop
a partir de fotos de producto. Corre completamente en tu PC, sin deploy.

---

## Requisitos del sistema

| Requisito | Versión mínima | Cómo verificar |
|---|---|---|
| Python | 3.11+ | `python --version` |
| FFmpeg | cualquiera reciente | `ffmpeg -version` |
| Git | cualquiera | `git --version` |

**Instalar FFmpeg en Windows:**
1. Descarga desde [ffmpeg.org/download](https://ffmpeg.org/download.html) → Windows → "Windows builds by BtbN"
2. Extrae el ZIP y copia la carpeta a `C:\ffmpeg`
3. Añade `C:\ffmpeg\bin` al PATH del sistema (Panel de control → Variables de entorno)
4. Verifica: `ffmpeg -version` en una terminal nueva

---

## Setup en un PC nuevo (paso a paso)

### 1. Clonar el repositorio

```bash
git clone https://github.com/TU_USUARIO/tiktok-video-gen.git
cd tiktok-video-gen
```

### 2. Crear y activar el entorno virtual

```bash
# Crear el entorno
python -m venv .venv

# Activar en Windows (PowerShell)
.venv\Scripts\Activate.ps1

# Activar en Windows (CMD)
.venv\Scripts\activate.bat

# Activar en Mac/Linux
source .venv/bin/activate
```

> El prompt de tu terminal debe mostrar `(.venv)` delante si está activo.

### 3. Instalar dependencias

```bash
pip install -r requirements.txt
```

> La primera vez tarda 2-5 minutos. Las siguientes veces usa la caché de pip.

### 4. Configurar las API keys

```bash
# Windows
copy .env.example .env

# Mac/Linux
cp .env.example .env
```

Abre `.env` con cualquier editor y rellena tus keys:

```env
GOOGLE_AI_API_KEY=AIza...          # Google AI Studio
FAL_KEY=...                        # fal.ai
MINIMAX_API_KEY=eyJ...             # Minimax
MINIMAX_VOICE_ID=Spanish_Male_...  # ID de tu voz clonada en Minimax
```

| Key | Dónde obtenerla | Coste |
|---|---|---|
| `GOOGLE_AI_API_KEY` | [aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey) | Gratis hasta 1M tokens/día |
| `FAL_KEY` | [fal.ai/dashboard/keys](https://fal.ai/dashboard/keys) | Pay-per-use (~$0.10/s video) |
| `MINIMAX_API_KEY` | [platform.minimaxi.com](https://platform.minimaxi.com/) | Pay-per-use |
| `MINIMAX_VOICE_ID` | Se genera desde la app (página Voces) | Incluido en Minimax |

> **El `.env` nunca se sube a git** — está en `.gitignore`.

### 5. Inicializar la base de datos

```bash
python -m src.db.init_db
```

Esto crea `data/app.db` con todas las tablas y un seed de 20 hooks en español.
Solo necesitas hacerlo una vez por PC.

### 6. (Opcional) Añadir música de fondo

Pon archivos MP3 de música libre de derechos en `data/music_stock/`.
Si está vacío, los videos se generan sin música de fondo.
Fuentes gratuitas: [pixabay.com/music](https://pixabay.com/music/), [freemusicarchive.org](https://freemusicarchive.org/)

### 7. Ejecutar la app

```bash
python -m streamlit run src/ui/app.py
```

> Usa `python -m streamlit` (no solo `streamlit`) para que Python incluya
> la raíz del proyecto en el path y los imports `from src.xxx` funcionen.

Se abrirá automáticamente en `http://localhost:8501`

---

## Sincronizar entre PCs con GitHub

### Subir cambios desde PC A

```bash
git add .
git commit -m "descripción del cambio"
git push origin main
```

### Obtener cambios en PC B

```bash
git pull origin main

# Si cambiaron los requirements:
pip install -r requirements.txt

# Si cambiaron los modelos de la DB:
python -m src.db.init_db
```

> **Importante:** `data/app.db` es local y está en `.gitignore`.
> Cada PC tiene su propia base de datos. Los videos generados (`outputs/`) tampoco se suben a git.

---

## Estructura del proyecto

```
tiktok-video-gen/
├── .env                  # secretos locales — NO en git
├── credentials.json      # OAuth Google Drive — NO en git
├── requirements.txt
├── README.md
├── data/
│   ├── app.db            # SQLite local — NO en git
│   └── music_stock/      # tus MP3s de música
├── outputs/              # videos finales generados
├── temp/                 # archivos intermedios (auto-limpieza)
├── logs/                 # app.log
├── notebooks/
│   └── phase0_test.ipynb # test del pipeline sin UI
└── src/
    ├── config.py         # tiers, modelos, constantes globales
    ├── db/               # SQLAlchemy models + init
    ├── pipeline/         # módulos del pipeline (Fase 2)
    ├── ui/               # Streamlit app + páginas
    └── utils/            # helpers de archivos
```

---

## Fases de desarrollo

| Fase | Estado | Descripción |
|---|---|---|
| Fase 1 | ✅ Completa | Estructura + DB + notebook de validación + UI base |
| Fase 2 | Pendiente | Pipeline completo + Google Drive |
| Fase 3 | Pendiente | Páginas extra (Voces, clonación) + pulido UI |

---

## Comandos útiles

```bash
# Ejecutar la app
python -m streamlit run src/ui/app.py

# Reinicializar la DB (borra y recrea)
python -m src.db.init_db

# Ejecutar notebook de prueba del pipeline
jupyter notebook notebooks/phase0_test.ipynb

# Limpiar archivos temporales manualmente
rm -rf temp/*

# Ver logs
tail -f logs/app.log
```

---

## Google Drive (Fase 2)

1. Crea un proyecto en [Google Cloud Console](https://console.cloud.google.com/)
2. Activa la **Google Drive API**
3. Crea credenciales OAuth 2.0 → tipo "Aplicación de escritorio"
4. Descarga `credentials.json` y ponlo en la raíz del proyecto
5. La primera vez, el browser te pedirá autorización → se guarda un `token.json`
