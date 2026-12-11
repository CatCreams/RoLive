<div align="center">

![RoLive](https://capsule-render.vercel.app/api?type=waving&color=gradient&customColorList=6,11,20&height=200&section=header&text=RoLive&fontSize=64&fontAlignY=38&desc=by%20McGame%20Studio&descAlignY=58&animation=fadeIn)

[![Typing SVG](https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=20&pause=1000&color=5865F2&center=true&vCenter=true&width=520&lines=TikTok+Live+%E2%86%92+Roblox;Gift%2C+like%2C+follow%2C+chat+real-time;Dibuat+oleh+McGame+Studio)](https://discord.gg/UPggSykdwM)

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)
![Roblox](https://img.shields.io/badge/Roblox-MessagingService-E2231A?logo=roblox&logoColor=white)
![TikTok](https://img.shields.io/badge/TikTok-Live-000000?logo=tiktok&logoColor=white)
[![YouTube](https://img.shields.io/badge/YouTube-@CatCreamGT-FF0000?logo=youtube&logoColor=white)](https://www.youtube.com/@CatCreamGT)
[![Discord](https://img.shields.io/badge/Discord-McGame%20Studio-5865F2?logo=discord&logoColor=white)](https://discord.gg/UPggSykdwM)

</div>

---

## Fitur

- **Event real-time**: gift, like, follow, chat dari TikTok Live
- **Push ke Roblox** via MessagingService
- **Fallback HTTP polling** (`/events/poll`, `/api/events`) kalau MessagingService bermasalah
- **Avatar proxy & cache** (memory + disk) dengan thumbnail RGBA
- **Leaderboard gifter** berbasis SQLite
- **Katalog gift** Eulerstream (gift → coin)
- **Dashboard monitoring** bawaan

## Alur Kerja

```
TikTok Live ──► RoLive (FastAPI) ──┬──► MessagingService ──► Game Roblox
                     │             │
                     │             └──► /events/poll (fallback) ◄── Game Roblox
                     ▼
              SQLite (leaderboard)
```

## Quick Start

```bash
git clone https://github.com/USERNAME/rolive.git
cd rolive
pip install -r requirements.txt
cp .env.example .env
python -m app.main
```

Atau via uvicorn:

```bash
uvicorn app.main:app --reload
```

Dashboard: `http://localhost:8000/`

## Konfigurasi

Isi `.env` (lihat `.env.example`). Semua env var dan konstanta terpusat di `app/config.py`.

| Variabel | Fungsi |
|---|---|
| `API_KEY` | Kunci untuk header `x-api-key` |
| `UNIVERSE_ID` | Universe ID game Roblox |
| `ROBLOX_GAME_URL` | URL game, ditampilkan di dashboard |

## Endpoint

Semua endpoint yang butuh auth memakai header `x-api-key`.

| Grup | Endpoint | Router |
|---|---|---|
| Session | `/session/start` `/stop` `/pause` `/resume` | `session.py` |
| Avatar | `/api/image-proxy`, `/api/avatar/*` | `avatar.py` |
| Leaderboard | `/api/leaderboard/*` | `leaderboard.py` |
| Dashboard | `/api/dashboard`, `/api/sessions`, `/events/poll`, `/api/events` | `dashboard.py` |
| Roblox | `/api/roblox/lookup` | `roblox.py` |

## Struktur Project

```
app/
├── main.py                  FastAPI app factory (wiring only)
├── config.py                Env var & constant terpusat
├── core/
│   ├── auth.py              Depends(require_api_key)
│   └── security.py          Validasi URL CDN TikTok & username
├── routers/                 HTTP layer, satu file = satu grup endpoint
│   ├── session.py
│   ├── avatar.py
│   ├── leaderboard.py
│   ├── dashboard.py
│   └── roblox.py
├── services/                Business logic, tidak tahu soal HTTP
│   ├── tiktok_service.py        Session manager + wiring event TikTokLive
│   ├── avatar_service.py        Fetch/cache avatar + RGBA thumbnail
│   ├── leaderboard_service.py   SQLite gifter leaderboard
│   └── gift_service.py          Katalog gift Eulerstream
└── static/
    ├── dashboard.html
    └── favicon.svg
```

## Deploy

Entrypoint: `app.main:app` (sudah diatur di `Procfile`).

## Changelog

- Entrypoint berubah dari `main:app` ke `app.main:app`
- `sqlite3` dihapus dari `requirements.txt` (modul stdlib)
- `asyncpg` dihapus (tidak dipakai, storage tetap SQLite)
- Semua log `print()` sekarang full English
- `dashboard.html` di-serve via `StaticFiles`/`FileResponse`
- Game URL di dashboard diisi dari `/api/dashboard` (`settings.ROBLOX_GAME_URL`)

## Komunitas

Update, bantuan, dan info lainnya ada di Discord.

[![Discord](https://img.shields.io/badge/Join-Discord%20McGame%20Studio-5865F2?style=for-the-badge&logo=discord&logoColor=white)](https://discord.gg/UPggSykdwM)
[![YouTube](https://img.shields.io/badge/Subscribe-YouTube-FF0000?style=for-the-badge&logo=youtube&logoColor=white)](https://www.youtube.com/@CatCreamGT)

<div align="center">

![Footer](https://capsule-render.vercel.app/api?type=waving&color=gradient&customColorList=6,11,20&height=100&section=footer)

**© McGame Studio**

</div>
