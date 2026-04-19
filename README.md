# SynthAI Pro

ระบบ AI อัจฉริยะสำหรับการสังเคราะห์และวิเคราะห์ข้อมูล สร้างด้วย FastAPI, Next.js, PostgreSQL + pgvector, Redis, Celery และ MinIO

## คุณสมบัติหลัก

- **AI Chat & Completion**: รองรับ GPT-4, Claude, และโมเดล Hugging Face
- **Vector Search**: ค้นหาแบบเวกเตอร์ด้วย pgvector
- **Document Processing**: ประมวลผล PDF, Word, Markdown และอื่นๆ
- **File Storage**: จัดเก็บไฟล์ด้วย MinIO (S3-compatible)
- **Background Tasks**: ประมวลผลงานแบบพื้นหลังด้วย Celery
- **Real-time Features**: WebSocket สำหรับการอัปเดตแบบเรียลไทม์

## สถาปัตยกรรมระบบ

```
┌─────────────────────────────────────────────────────────────┐
│                        Nginx (Reverse Proxy)                 │
│                    Port: 80, 443                            │
└─────────────────────────────────────────────────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        │                     │                     │
        ▼                     ▼                     ▼
┌──────────────┐    ┌──────────────────┐    ┌──────────────┐
│  Frontend    │    │     Backend      │    │    MinIO     │
│  Next.js     │◄──►│    FastAPI       │◄──►│  (S3 API)    │
│  Port: 3000  │    │    Port: 8000    │    │  Port: 9000  │
└──────────────┘    └──────────────────┘    └──────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        │                     │                     │
        ▼                     ▼                     ▼
┌──────────────┐    ┌──────────────────┐    ┌──────────────┐
│ PostgreSQL   │    │     Redis        │    │ Celery Worker│
│ + pgvector   │    │   (Cache/MQ)     │    │  Background  │
│ Port: 5432   │    │    Port: 6379    │    │   Tasks      │
└──────────────┘    └──────────────────┘    └──────────────┘
```

## ความต้องการของระบบ

- Docker Engine 24.0+
- Docker Compose 2.20+
- หน่วยความจำ RAM 8GB+ (แนะนำ 16GB)
- พื้นที่ดิสก์ 50GB+

## การติดตั้ง

### 1. โคลนโปรเจกต์

```bash
git clone https://github.com/your-org/synthai-pro.git
cd synthai-pro
```

### 2. สร้างไฟล์ Environment

```bash
cp .env.example .env
```

แก้ไขไฟล์ `.env` และตั้งค่าตัวแปรต่างๆ:

```bash
# ตั้งค่าที่จำเป็น
SECRET_KEY=your-super-secret-key
POSTGRES_PASSWORD=your-secure-password
MINIO_ROOT_PASSWORD=your-secure-password

# API Keys
OPENAI_API_KEY=sk-your-openai-key
ANTHROPIC_API_KEY=sk-ant-your-anthropic-key
HUGGINGFACE_API_KEY=hf-your-huggingface-token
```

### 3. เริ่มต้นระบบ

```bash
# สร้างและเริ่มต้นทุก services
docker-compose up -d

# หรือสร้างใหม่ทั้งหมด
docker-compose up -d --build
```

### 4. ตรวจสอบสถานะ

```bash
# ดูสถานะ containers
docker-compose ps

# ดู logs
docker-compose logs -f

# ดู logs ของ service ใด service หนึ่ง
docker-compose logs -f backend
```

## การเข้าถึง Services

| Service | URL | คำอธิบาย |
|---------|-----|----------|
| Frontend | http://localhost | หน้าเว็บแอปพลิเคชัน |
| Backend API | http://localhost/api | REST API |
| API Docs | http://localhost/api/docs | Swagger UI |
| MinIO Console | http://localhost:9001 | จัดการไฟล์ |
| MinIO API | http://localhost:9000 | S3 API |

## คำสั่งที่ใช้บ่อย

### Docker Compose

```bash
# เริ่มต้นทุก services
docker-compose up -d

# หยุดทุก services
docker-compose down

# หยุดและลบ volumes (ข้อมูลจะหาย!)
docker-compose down -v

# รีสตาร์ท service
docker-compose restart backend

# สร้างใหม่และเริ่มต้น
docker-compose up -d --build

# ดู logs
docker-compose logs -f [service-name]

# รันคำสั่งใน container
docker-compose exec backend python -m pytest
docker-compose exec db psql -U synthai -d synthai_pro
```

### Database

```bash
# รัน migrations
docker-compose exec backend alembic upgrade head

# สร้าง migration ใหม่
docker-compose exec backend alembic revision --autogenerate -m "description"

# เข้าไปใน PostgreSQL
docker-compose exec db psql -U synthai -d synthai_pro

# สำรองฐานข้อมูล
docker-compose exec db pg_dump -U synthai synthai_pro > backup.sql

# กู้คืนฐานข้อมูล
docker-compose exec -T db psql -U synthai -d synthai_pro < backup.sql
```

### MinIO

```bash
# สร้าง bucket ใหม่
docker-compose exec minio mc mb local/my-bucket

# ดูรายการ buckets
docker-compose exec minio mc ls local

# อัปโหลดไฟล์
docker-compose exec minio mc cp /path/to/file local/my-bucket/
```

## โครงสร้างโปรเจกต์

```
synthai-pro/
├── docker-compose.yml      # คอนฟิก Docker Compose
├── .env.example            # ตัวอย่าง environment variables
├── nginx.conf              # คอนฟิก Nginx
├── README.md               # เอกสารนี้
│
├── backend/                # FastAPI Backend
│   ├── Dockerfile          # Docker image สำหรับ backend
│   ├── requirements.txt    # Python dependencies
│   ├── .gitignore
│   └── app/                # โค้ดแอปพลิเคชัน
│       ├── __init__.py
│       ├── main.py         # Entry point
│       ├── core/           # Core modules
│       ├── api/            # API routes
│       ├── models/         # Database models
│       ├── schemas/        # Pydantic schemas
│       ├── services/       # Business logic
│       └── utils/          # Utilities
│
├── frontend/               # Next.js Frontend
│   ├── Dockerfile          # Docker image สำหรับ frontend
│   ├── package.json        # Node dependencies
│   ├── .gitignore
│   ├── next.config.js      # Next.js config
│   ├── tailwind.config.js  # Tailwind CSS config
│   └── src/                # โค้ดแอปพลิเคชัน
│       ├── app/            # App router
│       ├── components/     # React components
│       ├── hooks/          # Custom hooks
│       ├── lib/            # Utilities
│       └── styles/         # CSS styles
│
└── ssl/                    # SSL certificates (production)
    ├── nginx.crt
    └── nginx.key
```

## การพัฒนา

### โหมด Development

```bash
# รัน backend ในโหมด development (มี hot-reload)
docker-compose -f docker-compose.yml -f docker-compose.dev.yml up backend

# รัน frontend ในโหมด development
npm run dev
```

### การทดสอบ

```bash
# รัน unit tests
docker-compose exec backend pytest

# รัน tests พร้อม coverage
docker-compose exec backend pytest --cov=app --cov-report=html

# รัน e2e tests
cd frontend && npm run test:e2e
```

### Code Quality

```bash
# Format code (backend)
docker-compose exec backend black app/
docker-compose exec backend isort app/

# Lint code (backend)
docker-compose exec backend flake8 app/
docker-compose exec backend mypy app/

# Format code (frontend)
cd frontend && npm run lint
```

## การ Deploy บน Production

### 1. เตรียม Server

```bash
# อัปเดตระบบ
sudo apt update && sudo apt upgrade -y

# ติดตั้ง Docker
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER

# ติดตั้ง Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/download/v2.23.0/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose
```

### 2. ตั้งค่า SSL Certificate

```bash
# สร้าง self-signed certificate (สำหรับ development)
mkdir -p ssl
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout ssl/nginx.key \
  -out ssl/nginx.crt \
  -subj "/C=TH/ST=Bangkok/L=Bangkok/O=SynthAI/CN=localhost"

# หรือใช้ Let's Encrypt (สำหรับ production)
sudo apt install certbot
sudo certbot certonly --standalone -d yourdomain.com
```

### 3. Deploy

```bash
# โคลนโปรเจกต์
git clone https://github.com/your-org/synthai-pro.git
cd synthai-pro

# สร้าง .env
cp .env.example .env
nano .env  # แก้ไขค่าต่างๆ

# รันระบบ
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

## การแก้ไขปัญหา

### ปัญหาทั่วไป

#### 1. Container ไม่สามารถเริ่มต้นได้

```bash
# ตรวจสอบ logs
docker-compose logs [service-name]

# ตรวจสอบ port ที่ใช้งาน
sudo lsof -i :5432
sudo lsof -i :6379
sudo lsof -i :8000
sudo lsof -i :3000
```

#### 2. Database connection error

```bash
# ตรวจสอบว่า PostgreSQL ทำงานอยู่
docker-compose ps db

# รีเซ็ต database (ระวัง: ข้อมูลจะหาย!)
docker-compose down -v
docker-compose up -d db
```

#### 3. Permission denied

```bash
# แก้ไข permissions
sudo chown -R $USER:$USER .
chmod -R 755 .
```

#### 4. Out of memory

```bash
# เพิ่ม swap
sudo fallocate -l 4G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
```

## การสนับสนุน

- 📧 Email: support@synthai.pro
- 💬 Discord: [Join our Discord](https://discord.gg/synthai)
- 📖 Documentation: [https://docs.synthai.pro](https://docs.synthai.pro)
- 🐛 Issues: [GitHub Issues](https://github.com/your-org/synthai-pro/issues)

## การมีส่วนร่วม

เรายินดีรับ contributions! กรุณาอ่าน [CONTRIBUTING.md](CONTRIBUTING.md) สำหรับรายละเอียด

## License

โปรเจกต์นี้เผยแพร่ภายใต้ [MIT License](LICENSE)

## ขอบคุณ

- [FastAPI](https://fastapi.tiangolo.com/)
- [Next.js](https://nextjs.org/)
- [PostgreSQL](https://www.postgresql.org/)
- [pgvector](https://github.com/pgvector/pgvector)
- [Redis](https://redis.io/)
- [Celery](https://docs.celeryq.dev/)
- [MinIO](https://min.io/)

---

<p align="center">
  Made with ❤️ by SynthAI Team
</p>
