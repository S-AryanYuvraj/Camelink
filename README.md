# Camelink 🐫🔗

**Camelink** is a high-performance URL shortener and multi-channel marketing attribution platform. It enables marketing teams and creators to associate a single destination URL (e.g., an Amazon product page, newsletter, or e-commerce drop) with multiple channel-tagged short links (e.g., `linkforge.com/insta23`, `linkforge.com/tw23`, `linkforge.com/email23`), log click telemetry asynchronously, and evaluate conversion performance through an intuitive React dashboard.

---

## 🌟 Key Features

- **Multi-Channel Campaign Attribution:** Create one campaign with a canonical destination URL, then spawn $n$ channel links (`instagram`, `twitter`, `email`, `tiktok`, `qr-flyer`, etc.) or custom aliases.
- **Sub-Millisecond Redirects:** Redirect lookups are cached in Redis (`O(1)`).
- **Asynchronous Click Telemetry:** Click logging (IP hashing, device type, browser, OS, referrer, timestamp) runs in background workers without blocking visitor redirects.
- **Deep Analytics Dashboard:**
  - Real-time click volume and unique visitor ratio.
  - Channel attribution ranking and percentage share.
  - Time-series area charts (7-day, 14-day, 30-day views).
  - Device, OS, and Referrer breakdowns.
  - One-click CSV export of click attribution logs.
- **QR Code Engine:** Instant vector & PNG QR codes for every channel slot.
- **Enterprise-Ready Cloud Infra:**
  - Infrastructure as Code with **Terraform** (AWS VPC, Subnets, EC2, S3, Security Groups).
  - Automated configuration management and zero-downtime deployment with **Ansible**.
  - System watchdog & health alerts with **Monit**.
  - Continuous integration and deployment with **GitHub Actions**.

---

## 🏗️ Tech Stack

| Layer | Technologies |
|---|---|
| **Frontend** | React 19, TypeScript, Vite, Tailwind CSS v4, Lucide Icons, Recharts, QRCode |
| **Backend** | Python 3.13, FastAPI (Async), SQLAlchemy 2.0 (asyncpg / aiosqlite), Pydantic v2, PyJWT, Bcrypt, user-agents |
| **Database & Cache** | PostgreSQL 16, Redis 7 (with resilient local in-memory fallback) |
| **Cloud (AWS)** | EC2 (Ubuntu 24.04), VPC, S3, Elastic IP, Security Groups |
| **IaC & Automation** | Terraform, Ansible, Docker, Docker Compose |
| **Monitoring & CI/CD** | Monit, GitHub Actions |

---

## 🚀 Quickstart (Local Development)

### 1. Clone & Set Up Backend

```bash
cd backend
python -m venv venv

# Windows
.\venv\Scripts\activate
# Linux/macOS
source venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
- API Docs: `http://localhost:8000/docs`
- Healthcheck: `http://localhost:8000/health`

### 2. Set Up Frontend

```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` to access the Camelink dashboard.

---

## 🐳 Docker Compose (Full Stack)

To run PostgreSQL, Redis, and the FastAPI backend together:

```bash
docker compose up --build -d
```

---

## ☁️ Cloud Infrastructure & Deployment (AWS)

### 1. Provision AWS Infra via Terraform

```bash
cd infra/terraform
terraform init
terraform plan
terraform apply
```

Outputs your public EC2 Elastic IP and S3 bucket endpoint.

### 2. Configure EC2 Server with Ansible

Update `infra/ansible/inventory.ini` with your provisioned EC2 Elastic IP and SSH key, then run:

```bash
cd infra/ansible
ansible-playbook -i inventory.ini playbooks/setup.yml
```
This automatically configures:
- Docker CE & Compose plugin
- Nginx reverse proxy with gzip and routing
- Monit uptime and system resource watchdog

### 3. Deploy Application

```bash
ansible-playbook -i inventory.ini playbooks/deploy.yml
```

---

## 🧪 Testing

Run backend tests (100% automated with pytest & async HTTP client):

```bash
cd backend
pytest
```
