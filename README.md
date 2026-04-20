# Tiktok Shop Gen

Herramienta local para generar videos cortos (10-20s, 9:16) para TikTok Shop
a partir de fotos de producto. Corre completamente en tu PC, sin deploy.

---

## Requisitos del sistema

Instala esto antes de empezar:

| Herramienta | Versión mínima | Cómo verificar |
|---|---|---|
| Python | 3.11+ | `python --version` |
| FFmpeg | cualquiera reciente | `ffmpeg -version` |
| Git | cualquiera | `git --version` |

**Instalar FFmpeg en Windows:**
1. Descarga desde [ffmpeg.org/download.html](https://ffmpeg.org/download.html) → Windows → "Windows builds by BtbN"
2. Extrae el ZIP y copia la carpeta a `C:\ffmpeg`
3. Añade `C:\ffmpeg\bin` al PATH del sistema:
   - Busca "Variables de entorno" en el menú inicio
   - En "Variables del sistema" → `Path` → "Editar" → "Nuevo" → `C:\ffmpeg\bin`
4. Abre una terminal nueva y verifica: `ffmpeg -version`

---

## Setup en un PC nuevo

### 1. Clonar el repositorio

```bash
git clone https://github.com/9ness/tiktokShop-generator.git
cd tiktokShop-generator
```

### 2. Crear el entorno virtual

```bash
python -m venv .venv
```

### 3. Activar el entorno virtual

```bash
# Windows PowerShell
.venv\Scripts\Activate.ps1

# Windows CMD
.venv\Scripts\activate.bat

# Mac / Linux
source .venv/bin/activate
```

> El prompt debe mostrar `(.venv)` al inicio si está activo.

### 4. Instalar dependencias

```bash
pip install -r requirements.txt
```

> La primera vez tarda 2-5 minutos.

### 5. Configurar las API keys

```bash
# Windows
copy .env.example .env

# Mac / Linux
cp .env.example .env
```

Abre `.env` con cualquier editor de texto y rellena tus keys:

```env
GOOGLE_AI_API_KEY=AIza...
FAL_KEY=...
MINIMAX_API_KEY=eyJ...
MINIMAX_VOICE_ID=...
```

| Variable | Dónde obtenerla |
|---|---|
| `GOOGLE_AI_API_KEY` | [aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey) |
| `FAL_KEY` | [fal.ai/dashboard/keys](https://fal.ai/dashboard/keys) |
| `MINIMAX_API_KEY` | [platform.minimaxi.com](https://platform.minimaxi.com/) |
| `MINIMAX_VOICE_ID` | Se genera desde la app en la página **Voces** |

> `.env` está en `.gitignore` y nunca se sube a GitHub.

### 6. Inicializar la base de datos

```bash
python -m src.db.init_db
```

Crea `data/app.db` con todas las tablas y 20 hooks de ejemplo en español.
Solo necesitas hacerlo una vez por PC.

### 7. (Opcional) Añadir música de fondo

Pon archivos MP3 libres de derechos en `data/music_stock/`.
Si está vacío los videos se generan sin música.
Fuentes gratuitas: [pixabay.com/music](https://pixabay.com/music/) · [freemusicarchive.org](https://freemusicarchive.org/)

### 8. Arrancar la app

```bash
python -m streamlit run src/ui/app.py
```

Se abre automáticamente en `http://localhost:8501`

> Usa siempre `python -m streamlit` (no `streamlit` a secas) para que los imports funcionen correctamente.

---

## Sincronizar entre PCs con GitHub

### Subir cambios desde el PC actual

```bash
git add .
git commit -m "descripción del cambio"
git push origin main
```

### Descargar cambios en otro PC

```bash
git pull origin main

# Si cambiaron los requirements:
pip install -r requirements.txt

# Si cambiaron los modelos de DB:
python -m src.db.init_db
```

> `data/app.db` y `outputs/` son locales y no se sincronizan por git.
> Cada PC tiene su propia base de datos y sus propios videos generados.

---

## Estructura del proyecto

```
tiktokShop-generator/
├── .env                  # tus API keys — NO en git
├── credentials.json      # OAuth Google Drive — NO en git
├── requirements.txt
├── README.md
├── data/
│   ├── app.db            # SQLite local — NO en git
│   └── music_stock/      # tus MP3s de música de fondo
├── outputs/              # videos finales generados
├── temp/                 # archivos intermedios (se limpian solos)
├── logs/                 # app.log
├── notebooks/
│   └── phase0_test.ipynb # test del pipeline sin UI
└── src/
    ├── config.py         # tiers, modelos, constantes
    ├── db/               # SQLAlchemy models + init
    ├── pipeline/         # módulos del pipeline (Fase 2)
    ├── ui/               # Streamlit app + páginas
    └── utils/            # helpers de archivos
```

---

## Comandos de uso frecuente

```bash
# Arrancar la app
python -m streamlit run src/ui/app.py

# Reinicializar la DB
python -m src.db.init_db

# Abrir notebook de prueba del pipeline
jupyter notebook notebooks/phase0_test.ipynb

# Limpiar archivos temporales
rm -rf temp/*

# Ver logs en tiempo real
tail -f logs/app.log       # Mac/Linux
Get-Content logs\app.log -Wait  # Windows PowerShell
```

---

## Fases de desarrollo

| Fase | Estado | Descripción |
|---|---|---|
| Fase 1 | ✅ Completa | Estructura + DB + UI Streamlit base |
| Fase 2 | Pendiente | Pipeline completo (fal.ai + Minimax + FFmpeg) + Google Drive |
| Fase 3 | Pendiente | Clonación de voz, mejoras UI, gráficos de coste |

---

## Google Drive (Fase 2)

1. Crea un proyecto en [console.cloud.google.com](https://console.cloud.google.com/)
2. Activa la **Google Drive API**
3. Crea credenciales OAuth 2.0 → tipo "Aplicación de escritorio"
4. Descarga `credentials.json` y ponlo en la raíz del proyecto
5. La primera vez el browser te pedirá autorización y se guardará `token.json`
