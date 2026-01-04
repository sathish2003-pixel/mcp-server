# Deployment Guide

## Render Deployment (Recommended)

### Step 1: Push Code to GitHub
```bash
git init
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/YOUR_USERNAME/browser-ai.git
git push -u origin main
```

### Step 2: Deploy Backend (Web Service)

1. Go to [Render Dashboard](https://dashboard.render.com)
2. Click **New > Web Service**
3. Connect your GitHub repo
4. Configure:
   - **Name**: `browser-ai-backend`
   - **Root Directory**: `backend`
   - **Runtime**: `Docker`
   - **Instance Type**: `Starter ($7/month)` - needed for Docker
5. Add Environment Variables:
   | Key | Value |
   |-----|-------|
   | `ANTHROPIC_API_KEY` | Your Anthropic API key |
   | `MONGO_DB_URI` | Your MongoDB connection string |
   | `MONGO_DB_NAME` | `MCP-CHATBOT` |
6. Click **Create Web Service**
7. Wait for deploy, copy the URL (e.g., `https://browser-ai-backend.onrender.com`)

### Step 3: Deploy Frontend (Static Site)

1. Click **New > Static Site**
2. Connect same GitHub repo
3. Configure:
   - **Name**: `browser-ai-frontend`
   - **Root Directory**: `frontend`
   - **Build Command**: `npm ci && npm run build`
   - **Publish Directory**: `dist`
4. Add Environment Variable:
   | Key | Value |
   |-----|-------|
   | `VITE_API_URL` | `https://browser-ai-backend.onrender.com` (your backend URL) |
5. Click **Create Static Site**

### Step 4: Done!
Your app is live at: `https://browser-ai-frontend.onrender.com`

---

## Quick Start (Docker)

### 1. Prerequisites
- Docker & Docker Compose installed
- Anthropic API key
- MongoDB Atlas connection string (or local MongoDB)

### 2. Setup Environment

```bash
# Copy environment template
cp .env.example .env.production

# Edit with your values
nano .env.production
```

### 3. Build & Run

```bash
# Development
docker-compose up --build

# Production
docker-compose -f docker-compose.prod.yml up --build -d
```

### 4. Access
- Frontend: http://localhost
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

---

## Manual Deployment

### Backend (VPS/EC2)

```bash
# Install dependencies
sudo apt update
sudo apt install python3.11 python3-pip nodejs npm

# Install Playwright browsers
npx playwright install-deps chromium
npx playwright install chromium

# Setup Python environment
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Run with gunicorn (production)
pip install gunicorn
gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker -b 0.0.0.0:8000
```

### Frontend (Static Hosting)

```bash
cd frontend
npm install
npm run build
# Upload dist/ folder to Vercel, Netlify, or S3
```

---

## Platform-Specific Guides

### Railway
1. Connect GitHub repo
2. Add environment variables in dashboard
3. Deploy backend and frontend as separate services

### Render
1. Create Web Service for backend (Docker)
2. Create Static Site for frontend
3. Add environment variables

### DigitalOcean App Platform
1. Create App from GitHub
2. Configure backend as Web Service
3. Configure frontend as Static Site

---

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `ANTHROPIC_API_KEY` | Yes | Claude API key |
| `MONGO_DB_URI` | Yes | MongoDB connection string |
| `MONGO_DB_NAME` | No | Database name (default: MCP-CHATBOT) |
| `DEBUG` | No | Enable debug mode (default: false) |

---

## Troubleshooting

### Playwright browsers not found
```bash
npx playwright install chromium
```

### MongoDB connection fails
- Check if IP is whitelisted in MongoDB Atlas
- Verify connection string format

### MCP server won't start
- Ensure Node.js 18+ is installed
- Check `npx` is available in PATH
