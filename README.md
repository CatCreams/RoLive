<div align="center">

![RoLive](https://capsule-render.vercel.app/api?type=waving&color=gradient&customColorList=6,11,20&height=220&section=header&text=RoLive&fontSize=70&fontAlignY=38&desc=TikTok%20Live%20%E2%86%92%20Roblox&descAlignY=58&animation=twinkling)

[![Typing SVG](https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=20&pause=1000&color=5865F2&center=true&vCenter=true&width=560&lines=TikTok+Live+%E2%86%92+Roblox;Gift%2C+like%2C+follow%2C+chat+real-time;Deploy+di+Railway%2C+VPS%2C+atau+RDP;Dibuat+oleh+McGame+Studio)](https://discord.gg/UPggSykdwM)

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)
![Roblox](https://img.shields.io/badge/Roblox-MessagingService-E2231A?logo=roblox&logoColor=white)
![TikTok](https://img.shields.io/badge/TikTokLive-7.0.1-000000?logo=tiktok&logoColor=white)
[![YouTube](https://img.shields.io/badge/YouTube-@CatCreams-FF0000?logo=youtube&logoColor=white)](https://www.youtube.com/@CatCreams)
[![Discord](https://img.shields.io/badge/Discord-McGame%20Studio-5865F2?logo=discord&logoColor=white)](https://discord.gg/UPggSykdwM)

<br>

[![Fitur](https://img.shields.io/badge/Fitur-5865F2?style=for-the-badge)](#fitur)
[![Roblox](https://img.shields.io/badge/Penggunaan%20di%20Roblox-E2231A?style=for-the-badge)](#penggunaan-di-roblox)
[![Download](https://img.shields.io/badge/Download%20Module-white?style=for-the-badge&logo=roblox&logoColor=2563EB)](https://github.com/CatCreams/rolive/releases/tag/RoLive)
[![Railway](https://img.shields.io/badge/Deploy%20Railway-0B0D0E?style=for-the-badge&logo=railway&logoColor=white)](#deploy-di-railway)
[![RDP](https://img.shields.io/badge/Deploy%20RDP%20Windows-0078D4?style=for-the-badge&logo=windows&logoColor=white)](#deploy-di-rdp-windows)
[![VPS](https://img.shields.io/badge/Deploy%20VPS%20Linux-FCC624?style=for-the-badge&logo=linux&logoColor=black)](#deploy-di-vps-linux)

<br>

<img src="https://skillicons.dev/icons?i=python,fastapi,sqlite,lua,windows,linux,github" alt="tech stack" />

</div>

---

## Tentang
RoLive adalah jembatan antara TikTok Live dan Roblox. Backend ini menangkap gift, like, follow, dan chat dari siaran TikTok Live, lalu mengirimkannya ke game Roblox secara real-time melalui MessagingService (dengan cadangan HTTP polling). Dengan RoLive, streamer dan developer bisa membuat game interaktif yang bereaksi langsung terhadap penontonnya, lengkap dengan leaderboard gifter, proxy avatar, dan dashboard monitoring.

## Fitur

- **Event real-time**: gift, like, follow, chat dari TikTok Live
- **Push ke Roblox** via MessagingService
- **Fallback HTTP polling** (`/events/poll`, `/api/events`) kalau MessagingService bermasalah
- **Avatar proxy & cache** (memory + disk) dengan thumbnail RGBA
- **Leaderboard gifter** berbasis SQLite, koin dihitung dari `diamond_count` gift
- **Katalog gift** Eulerstream (fallback kalau gift tidak membawa `diamond_count`)
- **Dashboard monitoring** bawaan

## Alur Kerja

```mermaid
sequenceDiagram
    participant T as TikTok Live
    participant R as RoLive (FastAPI)
    participant M as MessagingService
    participant G as Game Roblox
    T->>R: gift / like / follow / chat
    R->>R: simpan leaderboard (SQLite)
    R-->>M: push batch (topic TikTokEvents)
    M-->>G: event real-time
    G->>R: GET /events/poll (fallback)
    R-->>G: event dari antrean
```

## Quick Start

```bash
git clone https://github.com/CatCreams/RoLive.git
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

Isi `.env` untuk lokal, VPS, atau RDP, dan **Variables** untuk Railway. Semua env var dan konstanta terpusat di `app/config.py`. Variabel yang ada tapi kosong dianggap tidak diset, jadi nilai default dipakai.

| Variabel | Wajib | Fungsi |
|---|---|---|
| `API_KEY` | Ya | Kunci untuk header `x-api-key` (dipakai game dan dashboard) |
| `EULER_API_KEY` | Ya | API key Eulerstream untuk koneksi TikTok Live |
| `ROBLOX_API_KEY` | Disarankan | Open Cloud API key (permission `messaging-service`, operasi `universe-messaging-service:publish`). Tanpa ini hanya polling yang jalan |
| `UNIVERSE_ID` | Disarankan | Universe ID game Roblox |
| `BACKEND_URL` | Ya | URL publik backend (dipakai untuk URL avatar di `/api/sessions`) |
| `ROBLOX_GAME_URL` | Tidak | URL game, ditampilkan di dashboard |
| `PORT` | Tidak | Default `8080` |
| `DB_PATH` | Server: ya | Lokasi database. Default di folder aplikasi akan **hilang saat redeploy** di Railway, jadi arahkan ke volume atau folder di luar repo |
| `AVATAR_CACHE_DIR` | Tidak | Cache avatar. Boleh dikosongkan, avatar akan diunduh ulang |
| `TZ_OFFSET_HOURS` | Tidak | Default `7` |

## Penggunaan di Roblox

Game terhubung ke backend lewat module **`RoLive`**, yang berjalan di server game. Event diterima dari dua jalur sekaligus: MessagingService (cepat) dan polling `/events/poll` (cadangan). Event duplikat otomatis dibuang berdasarkan `eventId`.

### 1. Siapkan Roblox

1. Buka **Game Settings → Security → Allow HTTP Requests** dan aktifkan.
2. Buat API key di **Creator Dashboard → Open Cloud → API Keys**. Tambahkan `messaging-service`, pilih experience-mu, dan beri operasi `universe-messaging-service:publish`. Isi nilainya ke `ROBLOX_API_KEY` di backend, dan ID experience-nya ke `UNIVERSE_ID`.
3. Publish game. MessagingService hanya berfungsi di game yang sudah dipublish. Saat tes di Studio, event tetap masuk lewat polling.

### 2. Pasang module

Download module **RoLive** (sudah termasuk `Config`, `EventListener`, `SessionAPI`, `LeaderboardAPI`, `AvatarAPI`, `Status`, dan `AccountLink`) dari halaman **[Releases](https://github.com/CatCreams/rolive/releases/tag/RoLive)**, lalu drag masuk ke `ServerScriptService.RoliveServices.RoLive` di Roblox Studio. Setelah itu isi `Config`:

```lua
-- Location: ServerScriptService.RoliveServices.RoLive.Config
Config.BackendBaseUrl = "https://domain-backend-kamu"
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

<details>
<summary><b>Daftar fungsi RoLive</b></summary>

| Kategori | Fungsi |
|---|---|
| Event (signal) | `RoLive.GiftEvent()`, `ChatEvent()`, `LikeEvent()`, `FollowEvent()`, `StreamerConnectedEvent()`, `AnyEvent()` |
| Kontrol | `Start()`, `Stop()`, `Pause()`, `Resume()` |
| Sesi TikTok | `StartSession(username)`, `StopSession(username?)`, `PauseSession(username)`, `ResumeSession(username)`, `GetSessions()`, `GetActiveUsername()` |
| Status | `getStatus()`, `getStatusReason()`, `onStatusChanged(callback)` |
| Leaderboard | `getLeaderboardGlobal(limit?)`, `getLeaderboardStreamer(streamer, limit?)` |
| Avatar | `GetTikTokAvatarRGBA(uid)`, `GetAvatarRGBA(username, fallbackUrl?)`, `ClearAvatarCache(username)` |
| Lainnya | `GetDashboard()`, `GetTotalViewerCount()` |

</details>

<details>
<summary><b>Isi event</b></summary>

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

</details>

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

## Deploy

Entrypoint: `app.main:app` (sudah diatur di `Procfile`). Pilih salah satu:

| | Railway | RDP Windows | VPS Linux |
|---|---|---|---|
| Setup | Paling cepat | Sedang | Sedang |
| HTTPS & domain | Otomatis | Pasang sendiri (Caddy) | Pasang sendiri (Caddy) |
| Restart otomatis | Ya | Lewat NSSM | Lewat systemd |
| Perawatan server | Tidak ada | Kamu sendiri | Kamu sendiri |
| Kontrol | Terbatas | Penuh | Penuh |

### Deploy di Railway

1. Push repo ke GitHub. Di Railway pilih **New Project → Deploy from GitHub repo**.
2. Isi **Variables**: semua variabel pada tabel konfigurasi di atas.
3. Tambahkan **Volume** ke service backend, mount path `/data`, lalu isi `DB_PATH=/data/leaderboard.db`.
4. Di **Settings → Networking**, buat domain publik. Isi `BACKEND_URL` dengan domain itu (`https://...`), dan pakai juga di `Config.BackendBaseUrl` di Roblox.
5. Biarkan **1 replica**. Volume tidak bisa dipakai bersama replica, dan setiap redeploy ada jeda singkat.
6. Aktifkan **Backups** terjadwal di tab Backups, dan sesekali ekspor salinan database ke luar Railway.
7. Jangan commit `.env`. Simpan semua key di Variables.

Tanpa `DB_PATH` yang mengarah ke volume, `leaderboard.db` ikut terhapus setiap redeploy. Update berikutnya cukup `git push`, Railway deploy otomatis.

### Deploy di RDP Windows

<details>
<summary><b>Langkah lengkap (klik untuk membuka)</b></summary>

**1. Persiapan**

Pasang **Python 3.10+** dan **Git** dari situs resminya (centang *Add Python to PATH*), lalu unduh **NSSM** dari nssm.cc dan simpan `nssm.exe` di `C:\Windows\System32`.

**2. Ambil kode dan pasang dependensi** (PowerShell)

```powershell
git clone https://github.com/USERNAME/rolive.git C:\rolive
cd C:\rolive
python -m venv venv
.\venv\Scripts\pip install -r requirements.txt
copy .env.example .env
notepad .env
```

Isi `.env` seperti tabel konfigurasi. Simpan database di luar folder repo supaya `git pull` tidak menyentuhnya:

```
DB_PATH=D:\rolive-data\leaderboard.db
AVATAR_CACHE_DIR=D:\rolive-data\avatar_cache
```

Buat foldernya: `mkdir D:\rolive-data`.

**3. Jalankan sebagai Windows service**

```powershell
nssm install RoLive "C:\rolive\venv\Scripts\python.exe" "main.py"
nssm set RoLive AppDirectory C:\rolive
nssm set RoLive AppExit Default Restart
nssm set RoLive AppStdout C:\rolive\logs\out.log
nssm set RoLive AppStderr C:\rolive\logs\err.log
mkdir C:\rolive\logs
nssm start RoLive
```

Service otomatis hidup lagi setelah crash atau reboot.

**4. Buka akses ke internet**

Untuk tes cepat, buka port aplikasi:

```powershell
New-NetFirewallRule -DisplayName "RoLive 8080" -Direction Inbound -Protocol TCP -LocalPort 8080 -Action Allow
```

Untuk produksi, pakai domain dan **Caddy** (HTTPS otomatis). `Caddyfile`:

```
rolive.domainmu.com {
    reverse_proxy 127.0.0.1:8080
}
```

Buka port 80 dan 443, lalu arahkan record DNS domain ke IP server. Setelah itu tutup port 8080 dari luar.

**5. Update versi baru**

```powershell
cd C:\rolive
git pull
.\venv\Scripts\pip install -r requirements.txt
nssm restart RoLive
```

**6. Backup harian**

Jadwalkan skrip ini dengan Task Scheduler:

```powershell
C:\rolive\venv\Scripts\python.exe -c "import sqlite3, datetime; s=sqlite3.connect(r'D:\rolive-data\leaderboard.db'); d=sqlite3.connect(r'D:\backup\leaderboard_%s.db' % datetime.datetime.now().strftime('%Y%m%d_%H%M')); s.backup(d); d.close(); s.close()"
```

Salin hasilnya ke luar server secara berkala.

**Keamanan RDP:** jangan biarkan port 3389 terbuka untuk semua IP. Batasi hanya dari IP-mu atau lewat VPN, dan pakai password yang panjang.

**Troubleshooting**

| Masalah | Cek |
|---|---|
| Service tidak jalan | `nssm status RoLive`, lalu baca `C:\rolive\logs\err.log` |
| Tidak bisa diakses dari luar | Firewall Windows dan firewall panel penyedia VPS (port 8080, atau 80 dan 443 kalau pakai Caddy) |
| Leaderboard kosong setelah restart | `DB_PATH` harus mengarah ke folder yang ada dan di luar repo |

</details>

### Deploy di VPS Linux

<details>
<summary><b>Langkah lengkap (klik untuk membuka)</b></summary>

```bash
sudo apt update && sudo apt install -y python3 python3-venv git
sudo useradd -r -m rolive
sudo -u rolive git clone https://github.com/USERNAME/rolive.git /opt/rolive
cd /opt/rolive
sudo -u rolive python3 -m venv venv
sudo -u rolive ./venv/bin/pip install -r requirements.txt
sudo -u rolive cp .env.example .env
sudo mkdir -p /var/lib/rolive && sudo chown rolive /var/lib/rolive
```

Isi `/opt/rolive/.env`, termasuk `DB_PATH=/var/lib/rolive/leaderboard.db`.

Service systemd, `/etc/systemd/system/rolive.service`:

```ini
[Unit]
Description=RoLive
After=network.target

[Service]
User=rolive
WorkingDirectory=/opt/rolive
EnvironmentFile=/opt/rolive/.env
ExecStart=/opt/rolive/venv/bin/python main.py
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now rolive
sudo journalctl -u rolive -f      # lihat log
```

HTTPS dengan Caddy (`/etc/caddy/Caddyfile`):

```
rolive.domainmu.com {
    reverse_proxy 127.0.0.1:8080
}
```

Update versi baru:

```bash
cd /opt/rolive && sudo -u rolive git pull
sudo -u rolive ./venv/bin/pip install -r requirements.txt
sudo systemctl restart rolive
```

</details>

## Changelog

- TikTokLive naik dari `6.4.3` ke `7.0.1` (memperbaiki "WebSocket rejected ... implying detection"); `pyee` naik ke `13.0.1`
- Koin gift dihitung dari `gift.diamond_count`, katalog Eulerstream hanya fallback
- `_env()` menganggap variabel kosong sebagai tidak diset
- Panduan deploy untuk Railway, RDP Windows, dan VPS Linux; penjelasan penggunaan di Roblox
- Entrypoint berubah dari `main:app` ke `app.main:app`
- `sqlite3` dihapus dari `requirements.txt` (modul stdlib)
- `asyncpg` dihapus (tidak dipakai, storage tetap SQLite)
- Semua log `print()` sekarang full English
- `dashboard.html` di-serve via `StaticFiles`/`FileResponse`
- Game URL di dashboard diisi dari `/api/dashboard` (`settings.ROBLOX_GAME_URL`)



## Tampilan

<p align="center">
<img width="1366" height="697" alt="lobby-connecting" src="https://github.com/user-attachments/assets/666c6d2b-2a1d-4932-bf3a-f0d643397244" />
<img width="1366" height="697" alt="lobby-live" src="https://github.com/user-attachments/assets/1d1821ec-8542-493c-942d-f18d995e03ca" />
<img width="1366" height="697" alt="top-gift-leaderboard" src="https://github.com/user-attachments/assets/514daa6c-df30-46ed-999d-4b7ba811f285" />
</p>

## Komunitas

Update, bantuan, download module, dan info lainnya ada di Discord.

[![YouTube](https://img.shields.io/badge/YouTube-@CatCreams-FF0000?logo=youtube&logoColor=white)](https://www.youtube.com/@CatCreams)
[![Discord](https://img.shields.io/badge/Discord-McGame%20Studio-5865F2?logo=discord&logoColor=white)](https://discord.gg/UPggSykdwM)
[![Download](https://img.shields.io/badge/Download-RoLive%20Module-white?logo=roblox&logoColor=2563EB)](https://github.com/CatCreams/rolive/releases/tag/RoLive)

<div align="center">

![Footer](https://capsule-render.vercel.app/api?type=waving&color=gradient&customColorList=6,11,20&height=120&section=footer&animation=twinkling)

**© McGame Studio**

</div>
