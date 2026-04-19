# คู่มือเริ่มต้นใช้งาน SynthAI Pro สำหรับนักศึกษาฝึกงาน

> เอกสารนี้สอนตั้งแต่ "ยังไม่มีอะไรเลย" จนถึง "พัฒนาฟีเจอร์ใหม่และส่ง PR ได้"
> อ่านตามลำดับ ไม่ต้องข้ามขั้น ใช้เวลาประมาณ 1–2 ชั่วโมงสำหรับการตั้งค่าครั้งแรก

---

## สารบัญ

1. [ภาพรวมโปรเจกต์](#1-ภาพรวมโปรเจกต์)
2. [คอมพิวเตอร์ที่ใช้พัฒนา (Hardware)](#2-คอมพิวเตอร์ที่ใช้พัฒนา-hardware)
3. [โปรแกรมที่ต้องติดตั้ง](#3-โปรแกรมที่ต้องติดตั้ง)
4. [สมัคร GitHub และ clone โปรเจกต์](#4-สมัคร-github-และ-clone-โปรเจกต์)
5. [ตั้งค่าไฟล์ .env](#5-ตั้งค่าไฟล์-env)
6. [รันโปรเจกต์ครั้งแรกด้วย Docker](#6-รันโปรเจกต์ครั้งแรกด้วย-docker)
7. [โครงสร้างโปรเจกต์ (อยู่ตรงไหน)](#7-โครงสร้างโปรเจกต์-อยู่ตรงไหน)
8. [Workflow การพัฒนาในแต่ละวัน](#8-workflow-การพัฒนาในแต่ละวัน)
9. [คำสั่งที่ใช้บ่อย (Cheat Sheet)](#9-คำสั่งที่ใช้บ่อย-cheat-sheet)
10. [งานพัฒนาที่พบบ่อย (How-To)](#10-งานพัฒนาที่พบบ่อย-how-to)
11. [Git Workflow และการส่ง PR](#11-git-workflow-และการส่ง-pr)
12. [Troubleshooting (พบปัญหา? อ่านตรงนี้ก่อน)](#12-troubleshooting-พบปัญหา-อ่านตรงนี้ก่อน)
13. [แหล่งเรียนรู้เพิ่มเติม](#13-แหล่งเรียนรู้เพิ่มเติม)

---

## 1. ภาพรวมโปรเจกต์

**SynthAI Pro** คือแพลตฟอร์มสำหรับสร้างชุดข้อมูลฝึก AI (synthetic training data) คุณภาพสูง โดยใช้ "LLM Council" — เรียก AI หลายโมเดลพร้อมกันแล้วโหวต consensus ก่อนตัดสินใจ จากนั้นใช้ "LLM Judge" ประเมินคุณภาพอัตโนมัติ และส่งต่อให้คนตรวจ (HITL Review)

**Stack ที่ใช้**:
- **Backend**: FastAPI (Python 3.11) + SQLAlchemy 2.0 async + PostgreSQL + Redis + Celery
- **Frontend**: Next.js 14 (App Router) + TypeScript + Tailwind CSS + React Query
- **Infra**: Docker Compose จัดการทุกอย่างให้พร้อม 7 services (backend, frontend, db, redis, celery_worker, celery_beat, minio, nginx)

**สิ่งที่นักศึกษาต้องรู้พื้นฐาน** (ถ้ายังไม่รู้ ให้ไปเรียนใน YouTube/Udemy ก่อน 1–2 วัน):
- Python พื้นฐาน + ความเข้าใจ async/await
- TypeScript / React พื้นฐาน
- Git พื้นฐาน (commit, push, branch, merge)
- Command line พื้นฐาน (cd, ls, mkdir)
- ไม่จำเป็นต้องเก่ง Docker — ใช้แค่ `docker-compose up` ก็พอ

---

## 2. คอมพิวเตอร์ที่ใช้พัฒนา (Hardware)

### ขั้นต่ำ
- CPU: 4 cores ขึ้นไป
- RAM: **16 GB** (8 GB พอวิ่งได้แต่ช้ามาก ไม่แนะนำ)
- Disk: ว่างอย่างน้อย **30 GB** (Docker images + database + node_modules กินที่)
- OS: Windows 10/11, macOS 12+, หรือ Linux (Ubuntu 22.04+)

### แนะนำ
- RAM 32 GB
- SSD (NVMe ยิ่งดี — Docker เขียนอ่าน disk เยอะมาก)
- จอ 1920×1080 ขึ้นไป

### หากใช้ Windows
- ต้องเปิด **WSL 2** (Windows Subsystem for Linux) เพราะ Docker Desktop ต้องการ
- เปิด **Hyper-V** หรือ **Virtualization** ใน BIOS (ปกติเปิดอยู่แล้ว)

---

## 3. โปรแกรมที่ต้องติดตั้ง

ติดตั้งตามลำดับนี้:

### 3.1 Git (จำเป็น)

Git คือเครื่องมือจัดการ source code ใช้สำหรับดาวน์โหลด/อัปโหลด/แชร์ code กับทีม

- **Windows**: ดาวน์โหลดจาก https://git-scm.com/download/win → ติดตั้งโดยกด Next ทุกหน้า (ใช้ค่า default)
- **macOS**: เปิด Terminal แล้วพิมพ์ `git --version` → ถ้ายังไม่มี macOS จะถามให้ติดตั้ง Xcode Command Line Tools ให้กดยอมรับ
- **Linux**: `sudo apt install git -y`

ตรวจสอบว่าติดตั้งสำเร็จ:
```bash
git --version
# ควรเห็น: git version 2.xx.x
```

ตั้งค่าชื่อและอีเมลของคุณ (ใช้ครั้งเดียวต่อเครื่อง):
```bash
git config --global user.name "ชื่อจริงของคุณ"
git config --global user.email "your-email@example.com"
```

### 3.2 Docker Desktop (จำเป็น)

Docker คือโปรแกรมที่ทำให้รัน backend, database, redis, ฯลฯ ได้พร้อมกันโดยไม่ต้องติดตั้งทีละตัว

- **Windows / macOS**: ดาวน์โหลดจาก https://www.docker.com/products/docker-desktop/ → ติดตั้ง → เปิดโปรแกรมรอจน icon ตรงมุมขวาล่างเป็นสีเขียว
- **Linux**: ดู https://docs.docker.com/engine/install/ubuntu/

ตรวจสอบว่าติดตั้งสำเร็จ:
```bash
docker --version
# ควรเห็น: Docker version 24.x.x หรือใหม่กว่า

docker-compose --version
# ควรเห็น: Docker Compose version v2.x.x
```

> **สำคัญสำหรับ Windows**: หาก Docker บอกว่าต้องเปิด WSL 2 ให้ทำตามคำแนะนำในหน้าจอ (เปิด PowerShell แบบ Admin → `wsl --install` → restart เครื่อง)

### 3.3 VS Code (แนะนำมาก)

โปรแกรมแก้ code ที่นิยมที่สุด ฟรี

- ดาวน์โหลด: https://code.visualstudio.com/
- ติดตั้ง extension เหล่านี้ (กดปุ่ม Extensions ด้านซ้าย → ค้นหาแล้วกด Install):
  - **Python** (Microsoft)
  - **Pylance**
  - **ESLint**
  - **Prettier - Code formatter**
  - **Tailwind CSS IntelliSense**
  - **Docker** (Microsoft)
  - **GitLens — Git supercharged**
  - **Thunder Client** (สำหรับยิง API ทดสอบ)

### 3.4 Node.js (แนะนำ — สำหรับให้ VS Code มี autocomplete)

ไม่จำเป็นถ้ารันแบบ Docker อย่างเดียว แต่ติดตั้งไว้จะทำให้ TypeScript ใน editor ทำงานได้

- ดาวน์โหลด LTS version จาก https://nodejs.org/en (เลือกเวอร์ชัน 20.x)
- ตรวจสอบ: `node --version` → ควรเห็น v20.x.x

### 3.5 Python 3.11+ (แนะนำ — สำหรับให้ VS Code มี autocomplete)

ไม่จำเป็นถ้ารันแบบ Docker อย่างเดียว แต่ทำให้ Pylance ทำงานได้ดีขึ้น

- **Windows**: ดาวน์โหลดจาก https://www.python.org/downloads/ → **อย่าลืมติ๊ก "Add Python to PATH" ตอนติดตั้ง**
- **macOS**: `brew install python@3.11` (ถ้ายังไม่มี Homebrew ติดตั้งจาก https://brew.sh)
- **Linux**: `sudo apt install python3.11 python3.11-venv python3-pip -y`

ตรวจสอบ: `python --version` หรือ `python3 --version` → ควรเห็น 3.11.x หรือใหม่กว่า

---

## 4. สมัคร GitHub และ clone โปรเจกต์

### 4.1 สมัครบัญชี GitHub
- เข้า https://github.com/signup
- ใช้อีเมลจริง เพราะต้องยืนยัน
- ตั้ง username ที่จำง่าย — จะใช้ใน commit ทุกครั้ง

### 4.2 ขอให้พี่เลี้ยงเพิ่มคุณเข้า repo
- ส่ง GitHub username ให้พี่เลี้ยง (santipongto)
- พี่เลี้ยงจะเชิญเข้า private repo ของ SynthAI Pro
- ตอบรับคำเชิญในอีเมลหรือที่ https://github.com/notifications

### 4.3 ตั้งค่า authentication กับ GitHub

มี 2 วิธี เลือกอย่างใดอย่างหนึ่ง:

**วิธี A — Personal Access Token (ง่ายสุดสำหรับมือใหม่)**
1. เข้า https://github.com/settings/tokens
2. กด "Generate new token (classic)"
3. ตั้งชื่อ "synthai dev", เลือก scope `repo` ทั้งกลุ่ม
4. กด Generate → **copy token เก็บไว้** (จะเห็นได้แค่ครั้งเดียว!)
5. ตอน `git push` ครั้งแรก ระบบจะถามรหัสผ่าน → ใส่ token แทนรหัสผ่าน

**วิธี B — SSH key (ปลอดภัยกว่าและถาวร)**
```bash
# สร้าง key
ssh-keygen -t ed25519 -C "your-email@example.com"
# กด Enter ยอมรับค่า default ทุกครั้ง

# คัดลอก public key
# Windows:
cat ~/.ssh/id_ed25519.pub | clip
# macOS:
pbcopy < ~/.ssh/id_ed25519.pub
# Linux:
cat ~/.ssh/id_ed25519.pub  # แล้ว copy ด้วยมือ
```
แล้วเข้า https://github.com/settings/keys → "New SSH key" → paste ลงไป

### 4.4 Clone โปรเจกต์

เลือกโฟลเดอร์ที่จะเก็บโปรเจกต์ (เช่น `Documents` หรือ `Projects`) แล้วเปิด terminal:

```bash
# ย้ายไปโฟลเดอร์ที่ต้องการ
cd ~/Documents          # หรือ cd C:\Users\YourName\Documents

# Clone (ใช้ HTTPS)
git clone https://github.com/USERNAME/synthai-pro.git

# หรือใช้ SSH (ถ้าตั้ง SSH key แล้ว)
git clone git@github.com:USERNAME/synthai-pro.git

# เข้าโฟลเดอร์โปรเจกต์
cd synthai-pro
```

> เปลี่ยน `USERNAME` เป็น username ของเจ้าของ repo (พี่เลี้ยงจะบอก)

ตรวจสอบว่า clone สำเร็จ:
```bash
ls
# ควรเห็น: backend/  frontend/  docker-compose.yml  README.md  ฯลฯ
```

---

## 5. ตั้งค่าไฟล์ .env

`.env` คือไฟล์เก็บ "ความลับ" เช่น API key ของ OpenAI, รหัสผ่าน database — **ห้าม commit เข้า git เด็ดขาด** (ระบบมี `.gitignore` ป้องกันไว้แล้ว)

```bash
# คัดลอกไฟล์ตัวอย่าง
cp .env.example .env
```

เปิด `.env` ด้วย VS Code แล้วแก้ค่าที่จำเป็น:

```env
# Database — ใช้ค่า default ได้เลย
POSTGRES_USER=synthai
POSTGRES_PASSWORD=synthai_dev_password
POSTGRES_DB=synthai_pro

# JWT — ตั้งเป็นอะไรก็ได้ ยาวๆ สุ่มๆ
JWT_SECRET_KEY=change-me-to-something-random-and-long-at-least-32-chars

# LLM API Keys — *ไม่ใส่ก็รันได้* ระบบจะวิ่ง demo mode
# ถ้ามี key จริง ใส่ตัวใดตัวหนึ่งหรือทั้งหมดก็ได้
OPENAI_API_KEY=                  # ขอจาก https://platform.openai.com/api-keys
ANTHROPIC_API_KEY=               # ขอจาก https://console.anthropic.com/
GOOGLE_AI_API_KEY=               # ขอจาก https://aistudio.google.com/apikey
```

> **หมายเหตุสำคัญ**: หาก `.env` ไม่มี LLM API key ระบบจะรันใน "Demo Mode" — ใช้ stub provider สร้างข้อมูลตัวอย่างให้ flow ทำงานครบทุกขั้น แต่ข้อมูลที่ได้จะไม่ใช่ output จาก AI จริง เหมาะสำหรับการพัฒนา/ทดสอบ

---

## 6. รันโปรเจกต์ครั้งแรกด้วย Docker

เปิด terminal ในโฟลเดอร์ `synthai-pro/`:

```bash
# Build images และเริ่มทุก service
docker-compose up -d --build

# รอประมาณ 5–10 นาทีในครั้งแรก
# (ครั้งต่อไป build เร็วเพราะ cache แล้ว)
```

ตรวจสอบว่าทุก service พร้อม:
```bash
docker-compose ps
# ทุก service ต้องมี STATUS เป็น "Up" และ "(healthy)"
```

ถ้าทุกอย่างเขียวๆ เปิด browser:
- **เว็บแอป**: http://localhost
- **API docs (Swagger)**: http://localhost/api/docs
- **MinIO console (เก็บไฟล์)**: http://localhost:9003 (user: `minioadmin`, pass: `minioadmin`)

### 6.1 สมัครบัญชีผู้ใช้คนแรก

1. เข้า http://localhost → กดปุ่ม "สร้างบัญชีใหม่"
2. กรอกอีเมลและรหัสผ่าน (เช่น `intern@test.com` / `Intern1234!`)
3. กรอกชื่อแล้วกดสมัคร
4. หลังสมัครสำเร็จ ระบบจะพากลับมาหน้า login → กรอกข้อมูลเดิมเพื่อเข้าระบบ
5. ควรเห็น Dashboard

### 6.2 ทดสอบ flow สร้างชุดข้อมูล

1. กดเมนู "สร้างชุดข้อมูล" ฝั่งซ้าย
2. ทำตาม wizard 5 ขั้น (ตั้งชื่อ → schema → prompt → เลือกโมเดล → ยืนยัน)
3. ถ้าไม่มี LLM API key จะเห็น banner สีเหลือง "โหมดสาธิต" — ปกติ
4. กด "เริ่มสร้างชุดข้อมูล"
5. ระบบจะพาไปหน้า dataset detail พร้อม record ตัวอย่าง 1 ชิ้น

ถ้าทำได้ถึงจุดนี้ = ทุกอย่างพร้อมใช้งาน 🎉

### 6.3 หยุด/เริ่ม services

```bash
# หยุด (ข้อมูลใน DB ยังอยู่)
docker-compose down

# เริ่มใหม่
docker-compose up -d

# ดู log แบบ real-time (กด Ctrl+C เพื่อออก)
docker-compose logs -f backend
docker-compose logs -f frontend

# Reset ทุกอย่าง (ลบ database!) — ใช้เฉพาะตอนอยากเริ่มใหม่
docker-compose down -v
```

---

## 7. โครงสร้างโปรเจกต์ (อยู่ตรงไหน)

```
synthai-pro/
├── backend/                       # FastAPI (Python)
│   ├── app/
│   │   ├── api/                   # REST endpoints (ไฟล์ละ 1 module)
│   │   │   ├── auth.py            # /auth/login, /auth/register
│   │   │   ├── datasets.py        # /datasets/*
│   │   │   ├── generate.py        # /generate (LLM Council)
│   │   │   ├── notifications.py   # /notifications/* (กระดิ่งแจ้งเตือน)
│   │   │   ├── router.py          # ★ จุดรวม route ทั้งหมด
│   │   │   └── ...
│   │   ├── models/                # SQLAlchemy models (ตาราง DB)
│   │   ├── schemas/               # Pydantic schemas (request/response)
│   │   ├── services/              # Business logic
│   │   │   ├── llm_council.py     # ★ ระบบ multi-LLM consensus
│   │   │   ├── llm_judge.py       # ★ ระบบประเมินคุณภาพ
│   │   │   ├── notification_service.py
│   │   │   └── ...
│   │   ├── tasks/                 # Celery background jobs
│   │   ├── core/                  # config, security, llm_client
│   │   ├── config.py              # ★ env vars ทั้งหมด
│   │   ├── database.py            # async SQLAlchemy setup
│   │   ├── dependencies.py        # FastAPI Depends() (auth ฯลฯ)
│   │   └── main.py                # FastAPI app entrypoint
│   ├── alembic/                   # Database migrations
│   │   └── versions/              # ★ ทุกครั้งที่แก้ schema → สร้าง migration ที่นี่
│   ├── tests/                     # pytest test cases
│   ├── Dockerfile
│   └── requirements.txt           # Python dependencies
│
├── frontend/                      # Next.js (TypeScript)
│   ├── src/
│   │   ├── app/                   # ★ App Router — โฟลเดอร์ = route
│   │   │   ├── page.tsx           # หน้า / (Dashboard)
│   │   │   ├── auth/page.tsx      # หน้า /auth (Login/Register)
│   │   │   ├── generate/page.tsx  # หน้า /generate (Wizard)
│   │   │   ├── datasets/
│   │   │   │   ├── page.tsx       # หน้า /datasets (รายการ)
│   │   │   │   └── [id]/page.tsx  # หน้า /datasets/xxx (รายละเอียด)
│   │   │   └── ...
│   │   ├── components/            # React components ที่ใช้ซ้ำ
│   │   │   ├── ui/                # shadcn/ui (Button, Card, ...)
│   │   │   ├── layout/            # Header, Sidebar, MainLayout
│   │   │   └── ...
│   │   ├── lib/
│   │   │   ├── api.ts             # ★ Axios client + endpoints มัดรวม
│   │   │   ├── hooks/             # React Query hooks
│   │   │   └── auth.ts            # token storage utils
│   │   └── types/index.ts         # TypeScript types
│   ├── package.json
│   └── tsconfig.json
│
├── docker-compose.yml             # ★ คอนฟิก services ทั้งหมด
├── .env.example                   # template สำหรับ .env
├── .env                           # *ไฟล์ลับของคุณ — ห้าม commit*
├── README.md
├── ONBOARDING.md                  # ★ คู่มือเล่มนี้
└── CLAUDE.md                      # คำสั่งสำหรับ AI agent
```

**ไฟล์/โฟลเดอร์สำคัญที่ต้องรู้** (มี ★ กำกับ):
- `backend/app/api/router.py` — เปิดดูเพื่อรู้ว่ามี endpoint อะไรบ้าง
- `backend/app/services/llm_council.py` — หัวใจของระบบ
- `backend/app/config.py` — env vars ทั้งหมดอยู่ที่นี่
- `frontend/src/app/` — ทุกโฟลเดอร์คือ 1 หน้า
- `frontend/src/lib/api.ts` — ทุก endpoint ที่ frontend เรียก

---

## 8. Workflow การพัฒนาในแต่ละวัน

```
┌─────────────────────────────────────────────────────────────┐
│  เช้า: pull code ล่าสุด                                      │
│    git checkout main                                         │
│    git pull                                                  │
├─────────────────────────────────────────────────────────────┤
│  สร้าง branch ใหม่สำหรับงานวันนี้                            │
│    git checkout -b feature/add-export-pdf                    │
├─────────────────────────────────────────────────────────────┤
│  เปิด Docker (ถ้ายังไม่เปิด)                                  │
│    docker-compose up -d                                      │
├─────────────────────────────────────────────────────────────┤
│  แก้ code ใน VS Code                                         │
│    - Backend: hot-reload อัตโนมัติ (อาจรอ 2-3 วินาที)        │
│    - Frontend: hot-reload อัตโนมัติทันที                     │
├─────────────────────────────────────────────────────────────┤
│  ทดสอบใน browser ที่ http://localhost                        │
│  ดู log ถ้ามี error: docker-compose logs -f backend          │
├─────────────────────────────────────────────────────────────┤
│  Commit + push                                               │
│    git add .                                                 │
│    git commit -m "feat: add PDF export"                      │
│    git push -u origin feature/add-export-pdf                 │
├─────────────────────────────────────────────────────────────┤
│  เปิด Pull Request บน GitHub → ขอให้พี่เลี้ยงรีวิว            │
└─────────────────────────────────────────────────────────────┘
```

---

## 9. คำสั่งที่ใช้บ่อย (Cheat Sheet)

### Docker

```bash
docker-compose up -d                    # เริ่มทุก service เบื้องหลัง
docker-compose up -d --build            # rebuild image ก่อนเริ่ม
docker-compose down                     # หยุดทุก service (DB ยังอยู่)
docker-compose down -v                  # หยุด + ลบ database
docker-compose restart backend          # restart เฉพาะ backend
docker-compose ps                       # ดูสถานะ
docker-compose logs -f backend          # ดู log เรียลไทม์ (Ctrl+C ออก)
docker-compose exec backend bash        # เข้าไปใน container
docker-compose exec db psql -U synthai -d synthai_pro   # เข้า DB
```

### Backend (รันใน container)

```bash
# Test
docker-compose exec backend pytest
docker-compose exec backend pytest tests/test_auth.py
docker-compose exec backend pytest --cov=app

# Lint / format
docker-compose exec backend black app/
docker-compose exec backend isort app/
docker-compose exec backend flake8 app/

# Database migration
docker-compose exec backend alembic upgrade head            # apply migration ใหม่
docker-compose exec backend alembic downgrade -1            # ย้อน 1 step
docker-compose exec backend alembic revision --autogenerate -m "add user phone column"
```

### Frontend (รันใน container หรือใน host)

```bash
# ใน host (จากโฟลเดอร์ frontend/)
cd frontend
npm install
npm run dev          # dev server
npm run build        # production build
npm run lint
npm run type-check

# หรือใน container
docker-compose exec frontend npm run lint
```

### Git

```bash
git status                              # ดูว่าแก้ไฟล์อะไรไปบ้าง
git diff                                # ดู diff ของ working dir
git log --oneline -20                   # 20 commits ล่าสุด
git checkout main                       # สลับไป branch main
git checkout -b feature/my-feature      # สร้าง branch ใหม่
git add .                               # stage ทุกอย่าง
git add path/to/file                    # stage เฉพาะไฟล์
git commit -m "feat: ..."               # commit
git push -u origin feature/my-feature   # push ครั้งแรก
git push                                # push ครั้งต่อไป
git pull                                # ดึง code ล่าสุด
```

---

## 10. งานพัฒนาที่พบบ่อย (How-To)

### 10.1 เพิ่ม API endpoint ใหม่ (Backend)

ตัวอย่าง: เพิ่ม endpoint `GET /api/v1/datasets/{id}/preview` คืน 5 records แรก

**Step 1**: เปิด `backend/app/api/datasets.py` → เพิ่มฟังก์ชัน:

```python
@router.get("/{dataset_id}/preview")
async def preview_dataset(
    dataset_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    dataset = await _load_owned(db, dataset_id, current_user.id)

    rows = (await db.execute(
        select(GeneratedRecord)
        .where(GeneratedRecord.dataset_id == dataset_id)
        .limit(5)
    )).scalars().all()

    return ResponseBase(
        success=True,
        message="ok",
        data=[{"id": str(r.id), "data": r.data} for r in rows],
    )
```

**Step 2**: ไฟล์ `router.py` จะ include `datasets.router` อยู่แล้ว ไม่ต้องแก้

**Step 3**: ทดสอบที่ http://localhost/api/docs (Swagger จะ refresh เอง)

**Step 4**: เพิ่ม endpoint ใน `frontend/src/lib/api.ts`:
```typescript
datasets: {
  // ...
  preview: (id: string) => `/api/v1/datasets/${id}/preview`,
}
```

**Step 5**: ใช้ใน component:
```typescript
const { data } = useQuery({
  queryKey: ['preview', id],
  queryFn: () => api.get(endpoints.datasets.preview(id)).then(r => r.data.data),
});
```

### 10.2 เพิ่มหน้าใหม่ (Frontend)

ตัวอย่าง: เพิ่มหน้า `/help`

**Step 1**: สร้างไฟล์ `frontend/src/app/help/page.tsx`:
```tsx
'use client';

import { MainLayout } from '@/components/layout/MainLayout';
import { Card, CardContent } from '@/components/ui/card';

export default function HelpPage() {
  return (
    <MainLayout title="ช่วยเหลือ" subtitle="คำถามที่พบบ่อย">
      <Card>
        <CardContent className="p-6">
          <p>เนื้อหาช่วยเหลือ...</p>
        </CardContent>
      </Card>
    </MainLayout>
  );
}
```

**Step 2**: เพิ่มลิงก์ที่ `frontend/src/components/layout/AppSidebar.tsx`

**Step 3**: เปิด http://localhost/help — Next.js detect ให้เอง

### 10.3 แก้ schema ของ database (เพิ่ม column ใหม่)

**Step 1**: แก้ model ใน `backend/app/models/`
```python
# backend/app/models/dataset.py
class Dataset(Base):
    # ...
    is_archived: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
```

**Step 2**: สร้าง migration อัตโนมัติ
```bash
docker-compose exec backend alembic revision --autogenerate -m "add is_archived to datasets"
```

**Step 3**: เปิดดู migration ที่สร้าง (ใน `backend/alembic/versions/xxxx.py`) — อ่านดูว่าถูกต้องไหม

**Step 4**: รัน migration
```bash
docker-compose exec backend alembic upgrade head
```

**Step 5**: Commit ทั้ง model file + migration file ไปด้วยกัน

### 10.4 เพิ่ม background job (Celery)

ใช้สำหรับงานหนักที่ไม่ควรให้ user รอ เช่น generate ข้อมูล 1000 records

**Step 1**: สร้างไฟล์ใน `backend/app/tasks/my_task.py`
```python
from app.tasks.celery_app import celery_app

@celery_app.task(name="my_task.do_work")
def do_work(payload: dict):
    # งานที่ใช้เวลานาน
    return {"status": "done"}
```

**Step 2**: เพิ่มใน `backend/app/tasks/celery_app.py` ที่ `include=[...]`

**Step 3**: เรียกจาก API:
```python
from app.tasks.my_task import do_work
result = do_work.delay({"foo": "bar"})  # ส่ง async ไปที่ celery_worker
```

### 10.5 รันเทสต์

```bash
# รันเทสต์ทั้งหมด
docker-compose exec backend pytest

# รันไฟล์เดียว
docker-compose exec backend pytest tests/test_auth.py

# รัน 1 function
docker-compose exec backend pytest tests/test_auth.py::test_login_success

# พร้อม coverage report
docker-compose exec backend pytest --cov=app --cov-report=html
# เปิดดู report ที่ backend/htmlcov/index.html
```

---

## 11. Git Workflow และการส่ง PR

### กฎทอง
- **อย่า commit ลง `main` โดยตรง** — สร้าง branch เสมอ
- **commit message ใช้ prefix**: `feat:` (ฟีเจอร์ใหม่), `fix:` (แก้บั๊ก), `refactor:` (จัดระเบียบ), `docs:` (เอกสาร), `test:` (เทสต์)
- **commit บ่อยๆ** — แต่ละ commit ทำ 1 เรื่อง
- **อย่า push code ที่ยังรันไม่ได้** ไปที่ branch ที่คนอื่นใช้

### Step-by-step ส่ง PR ครั้งแรก

```bash
# 1. ดึง main ล่าสุด
git checkout main
git pull

# 2. สร้าง branch
git checkout -b feature/intern-add-pdf-export

# 3. แก้ code ตามปกติ

# 4. ทดสอบ — รันใน browser, ยิง API ดู, รัน pytest

# 5. ดูว่าเปลี่ยนอะไรไปบ้าง
git status
git diff

# 6. Stage + commit
git add .
git commit -m "feat: add PDF export option to dataset detail page"

# 7. Push
git push -u origin feature/intern-add-pdf-export

# 8. เปิด GitHub บน browser
#    จะเห็น banner เหลือง "Compare & pull request" → กด
#    ใส่หัวข้อ + คำอธิบายว่าทำอะไร
#    ใส่รูปภาพถ้าเป็น UI change (drag & drop ใส่ใน description)
#    กด "Create pull request"

# 9. รอพี่เลี้ยงรีวิว
#    - ถ้าขอแก้ → แก้ตามแล้ว commit + push เพิ่ม (ไม่ต้อง force-push)
#    - ถ้าผ่าน → พี่เลี้ยงจะ merge ให้

# 10. หลัง merge เสร็จ → ลบ branch ของตัวเอง
git checkout main
git pull
git branch -d feature/intern-add-pdf-export
```

### Pull Request ที่ดีควรมี
- **หัวข้อชัดเจน**: "Add PDF export to dataset detail" (ไม่ใช่ "อัปเดต")
- **คำอธิบาย**: ทำอะไร, ทำไม, ทดสอบยังไง
- **Screenshot**: ถ้าเป็น UI change
- **เกี่ยวข้องกับ issue ไหน**: เขียน "Closes #123"

---

## 12. Troubleshooting (พบปัญหา? อ่านตรงนี้ก่อน)

### ❌ `docker-compose up` ค้างนาน หรือ build fail
- **เช็ก disk space**: ต้องมีว่าง > 10 GB
- **ลองลบ cache**: `docker system prune -a` (ระวัง! ลบ image ที่ไม่ใช้ทั้งหมด)
- **เช็ก Docker Desktop**: เปิดอยู่หรือไม่ ตรงมุมขวาล่าง icon ต้องเป็นเขียว

### ❌ Port ชนกัน "port is already allocated"
- มีโปรแกรมอื่นใช้ port อยู่ (เช่น 80, 5432, 6379)
- หา process ที่ใช้: `netstat -ano | findstr :80` (Windows) / `lsof -i :80` (mac/linux)
- หรือเปลี่ยน port ใน `docker-compose.yml` (ฝั่งซ้ายของ `:`)

### ❌ Backend ขึ้น 500 error เวลาเรียก /generate
- เช็ก log: `docker-compose logs -f backend`
- ถ้าเห็น "OPENAI_API_KEY not configured" → ปกติ ระบบจะใช้ stub provider
- ถ้าเห็น error อื่น → copy error message แล้วถามพี่เลี้ยงหรือ Claude

### ❌ Frontend ขึ้น blank screen
- เปิด DevTools (F12) → tab Console → ดู error
- เช็ก log: `docker-compose logs -f frontend`
- ลอง hard refresh: Ctrl+Shift+R

### ❌ Login บอก "อีเมลหรือรหัสผ่านไม่ถูกต้อง"
- ลองสมัครใหม่ — บางทีตอน reset DB ผู้ใช้หาย
- หรือ check DB ตรงๆ:
  ```bash
  docker-compose exec db psql -U synthai -d synthai_pro -c "SELECT email FROM users;"
  ```

### ❌ Migration fail "relation already exists"
- DB ไม่ sync กับ alembic — ทางเร็วสุดคือ reset:
  ```bash
  docker-compose down -v       # ลบ DB
  docker-compose up -d         # เริ่มใหม่ — จะสร้าง schema ตาม model
  ```
- หรือ mark migration ว่ารันแล้ว: `alembic stamp head`

### ❌ `npm install` หรือ `pip install` ใน container ช้า/ค้าง
- เช็ก internet
- บางทีต้องตั้ง proxy ถ้าอยู่ในเครือข่ายมหาวิทยาลัย

### ❌ Hot-reload ไม่ทำงาน (แก้ code แล้วไม่ refresh)
- Backend: `docker-compose restart backend`
- Frontend: refresh browser (Ctrl+Shift+R) หรือ `docker-compose restart frontend`

### ❌ "Permission denied" ตอน mount volume (Linux)
- รันด้วย user ของตัวเอง: ตั้ง `USER_ID=$(id -u)` ใน `.env`

### ❌ ไม่รู้จะแก้ยังไง
1. Copy error message เต็มๆ
2. Google ก่อน (มีคนถามไว้แล้วเกือบทุก error)
3. ถ้ายังไม่เจอ → ถามพี่เลี้ยง / ถาม Claude / ถามใน Stack Overflow

---

## 13. แหล่งเรียนรู้เพิ่มเติม

### สำคัญที่สุด
- **FastAPI**: https://fastapi.tiangolo.com/tutorial/ (อ่านครบจะเก่ง backend ทันที)
- **Next.js App Router**: https://nextjs.org/docs/app
- **SQLAlchemy 2.0 (async)**: https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html
- **Tailwind CSS**: https://tailwindcss.com/docs (ใช้แค่ค้นหา class)

### ระดับกลาง
- **Pydantic v2**: https://docs.pydantic.dev/latest/
- **React Query**: https://tanstack.com/query/latest/docs/framework/react/overview
- **shadcn/ui**: https://ui.shadcn.com/docs (component ของ frontend นี้)
- **Alembic**: https://alembic.sqlalchemy.org/en/latest/tutorial.html
- **Celery**: https://docs.celeryq.dev/

### Git
- **Git tutorial (ภาษาไทย)**: https://www.youtube.com/results?search_query=git+tutorial+ภาษาไทย
- **Pro Git book (ฟรี)**: https://git-scm.com/book/en/v2
- **Visual Git Cheatsheet**: https://ndpsoftware.com/git-cheatsheet.html

### LLM / AI
- **OpenAI API docs**: https://platform.openai.com/docs
- **Anthropic API docs**: https://docs.anthropic.com/
- **Prompt engineering guide**: https://www.promptingguide.ai/

### Tools ที่มีประโยชน์
- **Postman / Thunder Client**: ทดสอบ API
- **DBeaver**: GUI ดู PostgreSQL (ฟรี) — connect ที่ `localhost:5432` user `synthai` pass `synthai_dev_password`
- **Bruno**: alternative ของ Postman (open source)

---

## 14. คำถามที่พบบ่อย

**Q: ต้องเขียนคอมเมนต์ใน code ไหม?**
A: เขียนเฉพาะตอน "ทำไม" ไม่ชัดเจน — ถ้า code อ่านเข้าใจอยู่แล้ว ไม่ต้องเขียน

**Q: ห้ามใช้ AI ช่วยเขียน code ไหม?**
A: ใช้ได้ แต่ต้องเข้าใจทุกบรรทัด ห้าม copy-paste แล้วส่ง PR โดยไม่อ่าน

**Q: ถ้า branch ของฉันตามหลัง main ไปไกล ทำยังไง?**
A: 
```bash
git checkout main
git pull
git checkout my-branch
git merge main          # หรือ git rebase main (advanced)
# แก้ conflict (ถ้ามี) → commit
```

**Q: เผลอ commit ไฟล์ที่ไม่ควร commit (เช่น .env)?**
A: รีบบอกพี่เลี้ยงทันที โดยเฉพาะถ้ามีรหัสผ่าน/API key — ต้อง revoke key เก่าและเขียนใหม่

**Q: เขียนภาษาไทยใน code ได้ไหม?**
A: ได้ในข้อความ user-facing (เช่น error message, label) แต่ตัวแปร/ฟังก์ชันใช้ภาษาอังกฤษเสมอ

**Q: PR ของฉันถูก reject ทำยังไง?**
A: อ่าน comment ของพี่เลี้ยง → แก้ตามแล้ว commit เพิ่ม → push → PR จะ update เอง

---

## ติดต่อพี่เลี้ยง

หากติดปัญหาที่แก้ไม่ได้:
1. ลองอ่าน error message อย่างน้อย 2 รอบ
2. ลอง Google
3. เช็กใน [Troubleshooting](#12-troubleshooting-พบปัญหา-อ่านตรงนี้ก่อน) ของคู่มือนี้
4. ถ้ายังไม่ได้ → ถามพี่เลี้ยง พร้อมแนบ:
   - Error message เต็มๆ
   - คำสั่งที่รัน
   - สิ่งที่ลองแก้ไปแล้ว

**ขอให้สนุกกับการเรียนรู้! 🚀**
