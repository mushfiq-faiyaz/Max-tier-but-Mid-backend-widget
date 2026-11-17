# 🚀 Universal Client Deployment Guide (Render Free Tier)

This repository is designed as a **ready-to-deploy client template**.
Every feature (AI streaming chat, RAG search, lead capture, admin dashboard, analytics) runs **100% standalone** using SQLite (`chroma_db/knowledge_base.sqlite`) with zero external database dependencies.

---

## ⚡ The 4-Step Workflow for Each New Client

### Step 1: Copy to a New GitHub Repository
1. Copy all files from this folder into your new client repository.
2. Initialize and link to the new client's GitHub repo:
   ```bash
   git init
   git remote add origin https://github.com/<your-username>/<client-repo>.git
   ```

### Step 2: Add Client Knowledge Base Documents
1. Empty or replace files inside the `docs/` folder with your client's documents (`.pdf` or `.txt`):
   - Price lists, services, FAQs, terms, policies, address & hours.
2. Build the SQLite knowledge base index:
   ```bash
   python ingest.py
   ```
   *(This parses the documents, creates embeddings with FastEmbed ONNX, and saves them into `chroma_db/knowledge_base.sqlite`)*

### Step 3: Customize Client Details
Open `client_config.py` and update:
- `CLIENT_NAME`: e.g., `"Dr. Smith Dental Clinic"` or `"Apex Law Partners"`
- `CLINIC_PHONE`: Client telephone number
- `CLINIC_EMAIL`: Contact email
- `CLINIC_ADDRESS`: Physical address
- `BOOKING_URL`: Link to calendar/booking page (Calendly, online booking system, etc.)
- `QUICK_ACTIONS`: 4 chips displayed above the input box (e.g., `["Book Consultation", "Pricing", "Emergency", "Opening Hours"]`)
- `SYSTEM_PROMPT`: Tailor the rules or boundaries for this industry if needed.

### Step 4: Push to GitHub & Deploy on Render
1. Push to GitHub:
   ```bash
   git add .
   git commit -m "Configure for new client"
   git push origin main
   ```
2. In Render Dashboard:
   - Click **New +** -> **Web Service**.
   - Connect your client's repository.
   - Choose **Docker** as Runtime.
   - Set the Environment Variables:
     - `GROQ_API_KEY`: your Groq API key (Required)
     - `AUTH_TOKEN`: your secure admin password token (e.g. `client_secret_token_123`)
     - `WIDGET_PUBLIC_TOKEN`: any random token string (e.g. `client_pub_token_987`)
     - `ENV`: `production`
   - Click **Deploy Web Service**.

---

## 📊 Client Features Included Out-of-the-Box

1. **AI Chat Widget (`/test.html` or embedded via `widget.js`)**:
   - Ultra-low memory (< 250MB RAM) on Render free tier.
   - Token streaming responses with instant time-to-first-token.
   - Fast fallback & anti-hallucination guardrails.
   - Embed on any website with: `<script src="https://<your-render-url>/widget.js"></script>`.

2. **Admin Dashboard (`/admin`)**:
   - Log in using your `AUTH_TOKEN`.
   - Real-time captured leads table with status tagging (`New`, `Contacted`, `Booked`, `Lost`).
   - One-click CSV export of captured GDPR-compliant leads.
   - Knowledge base uploader: Drag & drop new PDFs/TXTs directly through the UI.
   - Gap analysis: Tracks queries the bot couldn't answer so you can add missing docs.
