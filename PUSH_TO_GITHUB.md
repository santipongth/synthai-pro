# คู่มือการ Push Source Code ขึ้น GitHub

> เอกสารนี้สรุปขั้นตอนการนำ source code ของ SynthAI Pro ขึ้น GitHub repo ของตัวเอง
> เริ่มจากศูนย์ — สร้าง repo, ตรวจสอบความปลอดภัย, commit, แล้ว push

---

## Step 1 — เช็คความปลอดภัยก่อน Push (สำคัญที่สุด)

ห้าม push ไฟล์ที่มี API key หรือรหัสผ่านจริงเด็ดขาด

```bash
cd C:/Users/santi/Downloads/synthai-pro

# ยืนยันว่า .env ไม่ติดเข้า git
git ls-files | grep -E "(^|/)\.env$"
# ถ้าไม่มี output = ปลอดภัย ✅
# ถ้าเจอ .env = หยุด! รัน "git rm --cached .env" ก่อน

# เช็คไฟล์ลับที่อาจหลุด
git diff --cached | grep -iE "(api[_-]?key|secret|password|token)\s*=\s*['\"]?(sk-|xoxb-|ghp_|AIza|[a-zA-Z0-9]{20,})" | head -5
```

ถ้าเจอ key จริง — **หยุด** แล้ว:
1. Revoke key เก่าที่หลุดทันที (เปลี่ยนใหม่บนเว็บผู้ให้บริการ)
2. ย้าย key ออกจาก code → ใส่ใน `.env`
3. ค่อยกลับมาเริ่มใหม่

> หมายเหตุ: placeholder อย่าง `sk-your-openai-api-key-here` ใน `.env.example` ไม่ถือเป็น key จริง — push ได้

---

## Step 2 — สร้าง Repo เปล่าบน GitHub

1. เข้า https://github.com/new
2. กรอก:
   - **Repository name**: `synthai-pro`
   - **Description**: "AI synthetic training data platform"
   - **Visibility**: เลือก **Private** (แนะนำ) หรือ Public
   - **อย่าติ๊ก** "Add a README", "Add .gitignore", "Add a license"
     เพราะ repo ในเครื่องเรามีไฟล์พวกนี้อยู่แล้ว ติ๊กจะทำให้ push ไม่ผ่าน
3. กด **Create repository**
4. หน้าถัดมาจะเห็น URL ของ repo — เก็บไว้ เช่น
   `https://github.com/YOUR_USERNAME/synthai-pro.git`

---

## Step 3 — เคลียร์ Staged Changes ให้สะอาด

ถ้า repo เคยมี staging มาก่อน อาจมีไฟล์สถานะ `AM` (staged แล้วแก้ทับ) หรือ `AD` (staged แล้วลบ) — re-stage ให้ตรงกับสถานะจริง

```bash
cd C:/Users/santi/Downloads/synthai-pro

# Re-stage ทุกอย่างให้ตรงกับสถานะปัจจุบัน
git add -A

# เช็คอีกที — ควรเห็นแค่ A (added) และ D (deleted)
git status --short | head -20
```

---

## Step 4 — Commit (ใช้ commit เดียวก็พอสำหรับครั้งแรก)

```bash
git commit -m "Initial public release of SynthAI Pro

- FastAPI backend with LLM Council + LLM Judge pipeline
- Next.js 14 frontend with Thai UI
- Postgres + Redis + Celery + MinIO via docker-compose
- Notification center, dataset import/merge/split, dialogue generation
- Per-dataset judge rubrics, demo mode for offline development
- Includes ONBOARDING.md guide for new contributors"
```

ตรวจว่า commit สำเร็จ:
```bash
git log --oneline
```

> **หมายเหตุ Windows**: อาจเห็น warning "LF will be replaced by CRLF" จำนวนมาก — ปกติ ไม่ต้องสนใจ Git แค่บอกว่ากำลัง normalize line endings

---

## Step 5 — เปลี่ยนชื่อ Branch จาก `master` → `main`

GitHub default ใช้ `main` ในปัจจุบัน:

```bash
git branch -M main
git branch --show-current   # ต้องเห็น: main
```

---

## Step 6 — เชื่อมกับ GitHub Remote แล้ว Push

```bash
# เพิ่ม remote (ใช้ URL จาก Step 2 — เปลี่ยน YOUR_USERNAME)
git remote add origin https://github.com/YOUR_USERNAME/synthai-pro.git

# ตรวจว่าเพิ่มสำเร็จ
git remote -v

# Push ครั้งแรก (-u set upstream ให้ครั้งต่อไป push ง่าย)
git push -u origin main
```

ตอน Git ถามรหัสผ่าน:
- **HTTPS**: ใส่ Personal Access Token (สร้างที่ https://github.com/settings/tokens
  ดูใน `ONBOARDING.md` หัวข้อ 4.3 สำหรับขั้นตอนเต็ม)
- **SSH**: ถ้าตั้ง SSH key ไว้แล้ว จะไม่ถาม

---

## Step 7 — ตรวจผลบน GitHub

1. รีเฟรชหน้า GitHub repo → ควรเห็นไฟล์ทั้งหมด
2. เปิดดู `.env` — **ต้องไม่มี** (มีแค่ `.env.example`)
3. เปิดดู `README.md` และ `ONBOARDING.md` — ควรแสดง preview สวยๆ

---

## Step 8 (ทางเลือก) — ตั้งค่า Repo เพิ่มเติม

บนหน้า GitHub repo:

- **Settings → Collaborators** → เชิญนักศึกษาฝึกงาน (ใส่ GitHub username)
- **About** (มุมขวาบนหน้า repo) → ใส่ description + topic เช่น
  `synthetic-data` `llm` `fastapi` `nextjs`
- **Settings → Branches → Branch protection rules** → ป้องกัน `main`
  จากการ push ตรง บังคับให้ผ่าน Pull Request (ถ้าต้องการ)
- **Settings → Secrets and variables → Actions** → ถ้าจะตั้ง CI/CD ในอนาคต
  ใส่ API key ที่นี่ (ไม่ใช่ใน code)

---

## หากเจอปัญหา

| Error | วิธีแก้ |
|---|---|
| `remote: Repository not found` | URL ผิด หรือยังไม่ได้สิทธิ์ — เช็ค `git remote -v` |
| `Permission denied (publickey)` | SSH key ยังไม่ตั้ง — ใช้ HTTPS แทน หรือดู `ONBOARDING.md` 4.3B |
| `failed to push some refs` | Repo บน GitHub มี commit อยู่แล้ว → `git pull origin main --allow-unrelated-histories` แล้ว push อีกครั้ง |
| `large files detected` | มีไฟล์ > 100 MB — เช็ค `git ls-files \| xargs ls -la \| sort -k5 -rn \| head` |
| `support for password authentication was removed` | ต้องใช้ Personal Access Token แทนรหัสผ่าน — ดู Step 6 |

---

## คำสั่งทั้งหมดรวมเป็นบรรทัดเดียวพร้อม Copy-Paste

หลังจากสร้าง repo บน GitHub และเตรียม URL แล้ว:

```bash
cd C:/Users/santi/Downloads/synthai-pro
git add -A
git commit -m "Initial public release of SynthAI Pro"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/synthai-pro.git
git push -u origin main
```

---

## Workflow ครั้งต่อๆ ไป (หลัง Push ครั้งแรกแล้ว)

หลังจากครั้งแรกผ่านไปแล้ว ทุกครั้งที่แก้ code ใช้แค่ 3 คำสั่งนี้:

```bash
git add .
git commit -m "อธิบายว่าแก้อะไร"
git push
```

ถ้าทำงานเป็นทีม:
```bash
# เช้า — ดึง code ล่าสุดจากเพื่อน
git pull

# ระหว่างวัน — สร้าง branch แยกสำหรับงานใหม่
git checkout -b feature/my-new-feature

# ทำงาน → commit → push ขึ้น branch ของตัวเอง
git add .
git commit -m "feat: my work"
git push -u origin feature/my-new-feature

# เปิด Pull Request บน GitHub แล้วรอเพื่อน review
```

ดู workflow แบบเต็มที่ `ONBOARDING.md` หัวข้อ 8 และ 11

---

## ประวัติการ Push ครั้งแรกของ SynthAI Pro (ตัวอย่างจริง)

วันที่ push ครั้งแรก: 2026-04-19
Repo: https://github.com/santipongth/synthai-pro

ผลลัพธ์:
- 164 ไฟล์ถูก commit
- 2 commits ในประวัติ:
  - `Initial public release of SynthAI Pro` (commit ใหญ่)
  - `Fix test suite: SQLite compatibility and correct endpoint paths` (commit เก่า)
- Branch: `main`
- Remote: `origin`
