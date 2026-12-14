<div align="center">

![RoLive](https://capsule-render.vercel.app/api?type=waving&color=gradient&customColorList=6,11,20&height=200&section=header&text=RoLive&fontSize=64&fontAlignY=38&desc=by%20McGame%20Studio&descAlignY=58&animation=fadeIn)

[![Typing SVG](https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=20&pause=1000&color=5865F2&center=true&vCenter=true&width=520&lines=TikTok+Live+%E2%86%92+Roblox;Gift%2C+like%2C+follow%2C+chat+real-time;Dibuat+oleh+McGame+Studio)](https://discord.gg/UPggSykdwM)

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)
![Roblox](https://img.shields.io/badge/Roblox-MessagingService-E2231A?logo=roblox&logoColor=white)
![TikTok](https://img.shields.io/badge/TikTokLive-7.0.1-000000?logo=tiktok&logoColor=white)
[![YouTube](https://img.shields.io/badge/YouTube-@CatCreamGT-FF0000?logo=youtube&logoColor=white)](https://www.youtube.com/@CatCreamGT)
[![Discord](https://img.shields.io/badge/Discord-McGame%20Studio-5865F2?logo=discord&logoColor=white)](https://discord.gg/UPggSykdwM)

</div>

---

## Fitur

- **Event real-time**: gift, like, follow, chat dari TikTok Live
- **Push ke Roblox** via MessagingService
- **Fallback HTTP polling** (`/events/poll`, `/api/events`) kalau MessagingService bermasalah
- **Avatar proxy & cache** (memory + disk) dengan thumbnail RGBA
- **Leaderboard gifter** berbasis SQLite, koin dihitung dari `diamond_count` gift
- **Katalog gift** Eulerstream (fallback kalau gift tidak membawa `diamond_count`)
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
python main.py
```

Atau via uvicorn:

```bash
uvicorn app.main:app --reload
```

Dashboard: `http://localhost:8080/` (sesuai `PORT`)

### requirements.txt

```
TikTokLive==7.0.1
pyee==13.0.1
fastapi
uvicorn
httpx
python-dotenv
Pillow
```

TikTokLive 7.x membutuhkan Python 3.10+ dan `pyee==13.0.1`. Versi lama (`6.4.3`, `pyee==11.1.1`) tidak kompatibel.

## Konfigurasi

Isi `.env` untuk lokal, atau **Variables** di Railway untuk server. Semua env var dan konstanta terpusat di `app/config.py`. Variabel yang ada tapi kosong dianggap tidak diset, jadi nilai default dipakai.

| Variabel | Wajib | Fungsi |
|---|---|---|
| `API_KEY` | Ya | Kunci untuk header `x-api-key` (dipakai game dan dashboard) |
| `EULER_API_KEY` | Ya | API key Eulerstream untuk koneksi TikTok Live |
| `ROBLOX_API_KEY` | Disarankan | Open Cloud API key (permission `messaging-service`, operasi `universe-messaging-service:publish`). Tanpa ini hanya polling yang jalan |
| `UNIVERSE_ID` | Disarankan | Universe ID game Roblox |
| `BACKEND_URL` | Ya | URL publik backend (dipakai untuk URL avatar di `/api/sessions`) |
| `ROBLOX_GAME_URL` | Tidak | URL game, ditampilkan di dashboard |
| `PORT` | Tidak | Default `8080` |
| `DB_PATH` | Di Railway: ya | Lokasi database. Default di folder aplikasi akan **hilang saat redeploy**; di Railway isi `/data/leaderboard.db` |
| `AVATAR_CACHE_DIR` | Tidak | Cache avatar. Boleh dikosongkan, avatar akan diunduh ulang |
| `TZ_OFFSET_HOURS` | Tidak | Default `7` |

## Penggunaan di Roblox

Game terhubung ke backend lewat module **`RoLive`**, yang berjalan di server game. Event diterima dari dua jalur sekaligus: MessagingService (cepat) dan polling `/events/poll` (cadangan). Event duplikat otomatis dibuang berdasarkan `eventId`.

### 1. Siapkan Roblox

1. Buka **Game Settings → Security → Allow HTTP Requests** dan aktifkan.
2. Buat API key di **Creator Dashboard → Open Cloud → API Keys**. Tambahkan `messaging-service`, pilih experience-mu, dan beri operasi `universe-messaging-service:publish`. Isi nilainya ke `ROBLOX_API_KEY` di backend, dan ID experience-nya ke `UNIVERSE_ID`.
3. Publish game. MessagingService hanya berfungsi di game yang sudah dipublish. Saat tes di Studio, event tetap masuk lewat polling.

### 2. Pasang module

Letakkan module `RoLive` (beserta `Config`, `EventListener`, `SessionAPI`, `LeaderboardAPI`, `AvatarAPI`, `Status`, dan `AccountLink`) di `ServerScriptService.RoliveServices.RoLive`, lalu isi `Config`:

```lua
-- Location: ServerScriptService.RoliveServices.RoLive.Config
Config.BackendBaseUrl = "https://domain-backend-kamu.up.railway.app"
Config.ApiKey = "ISI_DENGAN_API_KEY_BACKEND" -- sama dengan API_KEY di backend
Config.MessagingTopic = "TikTokEvents"
```

> **Jangan** taruh module ini di `ReplicatedStorage`, `StarterPlayer`, atau LocalScript. Kalau tidak, client bisa membaca `ApiKey`. Biarkan hanya di `ServerScriptService`, dan jangan membagikan file place yang berisi key asli.

### 3. Pakai di game

```lua
-- Location: ServerScriptService.RoliveServices.Main (Script)
local RoLive = require(script.Parent.RoLive)

RoLive.GiftEvent():Connect(function(event)
	if event.isFinal == false then return end -- abaikan streak yang belum selesai
	print(event.sender, event.giftName, "x" .. event.count)
end)

RoLive.ChatEvent():Connect(function(event)
	print(event.sender, event.message)
end)

RoLive.LikeEvent():Connect(function(event)
	print(event.sender, "like x" .. event.count)
end)

RoLive.FollowEvent():Connect(function(event)
	print(event.sender, "follow")
end)

RoLive.onStatusChanged(function(status)
	print("Status live:", status) -- idle, connecting, live, disconnected, paused
end)

RoLive.Start() -- mulai menerima event

-- Sambungkan ke TikTok Live (backend yang membuka koneksi)
RoLive.StartSession("username_tiktok")
```

### Fungsi yang tersedia

| Kategori | Fungsi |
|---|---|
| Event (signal) | `RoLive.GiftEvent()`, `ChatEvent()`, `LikeEvent()`, `FollowEvent()`, `StreamerConnectedEvent()`, `AnyEvent()` |
| Kontrol | `Start()`, `Stop()`, `Pause()`, `Resume()` |
| Sesi TikTok | `StartSession(username)`, `StopSession(username?)`, `PauseSession(username)`, `ResumeSession(username)`, `GetSessions()`, `GetActiveUsername()` |
| Status | `getStatus()`, `getStatusReason()`, `onStatusChanged(callback)` |
| Leaderboard | `getLeaderboardGlobal(limit?)`, `getLeaderboardStreamer(streamer, limit?)` |
| Avatar | `GetTikTokAvatarRGBA(uid)`, `GetAvatarRGBA(username, fallbackUrl?)`, `ClearAvatarCache(username)` |
| Lainnya | `GetDashboard()`, `GetTotalViewerCount()` |

### Isi event

| Field | Tipe | Keterangan |
|---|---|---|
| `eventId` | string | ID unik, dipakai untuk membuang duplikat |
| `type` | string | `gift`, `like`, `follow`, `chat`, atau `streamer_connected` |
| `username` | string | Username streamer TikTok |
| `timestamp` | number | Waktu event (unix) |
| `sender` | string | Nama tampilan pengirim |
| `senderUid` | string | `unique_id` TikTok pengirim (huruf kecil) |
| `giftId`, `giftName` | string | Khusus gift |
| `count` | number | Jumlah gift atau like |
| `isFinal` | boolean | `true` kalau gift (atau streak-nya) sudah selesai |
| `message` | string | Khusus chat (maks. 200 karakter) |

Payload MessagingService dibatasi sekitar 1 KB. Backend otomatis memecah batch yang terlalu besar dan memangkas pesan chat yang panjang.

## Endpoint

Endpoint bertanda 🔒 memakai header `x-api-key`.

| Grup | Endpoint | File |
|---|---|---|
| Session | 🔒 `POST /session/start` `/stop` `/pause` `/resume` | `routes/sessions.py` |
| Events | 🔒 `GET /events/poll`, `GET /api/events` | `routes/events.py` |
| Avatar | `GET /api/avatar/{username}` (`/base64`, `/rgba`), `GET /api/image-proxy`, 🔒 `DELETE /api/avatar/{username}/cache/clear` | `routes/avatar.py` |
| Leaderboard | `GET /api/leaderboard/global`, `/streamers`, `/{streamer}`, 🔒 `POST /api/leaderboard/gift` | `routes/leaderboard.py` |
| Dashboard | `GET /`, `/api/dashboard`, `/api/sessions` | `routes/dashboard.py` |
| Roblox | 🔒 `POST /api/roblox/lookup` | `routes/roblox.py` |

## Struktur Project

```
main.py                      Entrypoint (uvicorn.run app.main:app)
app/
├── main.py                  FastAPI app factory (wiring only)
├── config.py                Env var & constant terpusat
├── core/
│   ├── http.py              Shared httpx client
│   ├── tasks.py             Helper spawn() background task
│   └── security.py          require_api_key
├── db/
│   └── leaderboard.py       SQLite gifter leaderboard
├── routes/                  HTTP layer, satu file = satu grup endpoint
│   ├── sessions.py
│   ├── events.py
│   ├── avatar.py
│   ├── leaderboard.py
│   ├── dashboard.py
│   └── roblox.py
├── services/                Business logic, tidak tahu soal HTTP
│   ├── tiktok_client.py     Koneksi TikTokLive + wiring event
│   ├── sessions.py          Session manager + antrean event
│   ├── roblox.py            Push batch ke MessagingService + lookup user
│   ├── avatar.py            Fetch/cache avatar + RGBA thumbnail
│   └── gifts.py             Katalog gift Eulerstream
└── static/
    ├── index.html
    └── img/favicon.ico
```

## Deploy (Railway)

Entrypoint: `app.main:app` (sudah diatur di `Procfile`).

1. Tambahkan **Volume** ke service backend, mount path `/data`.
2. Isi **Variables**: semua variabel pada tabel konfigurasi di atas, dengan `DB_PATH=/data/leaderboard.db`.
3. Biarkan **1 replica**. Volume tidak bisa dipakai bersama replica, dan setiap redeploy ada jeda singkat.
4. Aktifkan **Backups** terjadwal pada volume, dan sesekali ekspor salinan database ke luar Railway.
5. Jangan commit `.env`. Simpan semua key di Variables.

Tanpa `DB_PATH` yang mengarah ke volume, `leaderboard.db` ikut terhapus setiap redeploy.

## Changelog

- TikTokLive naik dari `6.4.3` ke `7.0.1` (memperbaiki "WebSocket rejected ... implying detection"); `pyee` naik ke `13.0.1`
- Koin gift dihitung dari `gift.diamond_count`, katalog Eulerstream hanya fallback
- `_env()` menganggap variabel kosong sebagai tidak diset
- Penjelasan penggunaan di Roblox, deploy Railway, dan struktur project diperbarui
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
