# 🚀 ColdMail - Self-Hosted Cold Email Outreach

Production-ready cold email system with multi-inbox rotation, automated sequences, warmup engine, and reply detection. **Instantly.ai alternative**.

## ⚡ Quick Start

### Backend
```bash
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# Initialize database & generate encryption key
coldmail init

# Start API server
uvicorn app.main:app --reload
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

🌐 **Frontend**: http://localhost:3000  
🔌 **API**: http://localhost:8000  
📚 **Docs**: http://localhost:8000/docs

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 📨 **Multi-Inbox Rotation** | Distribute sends across multiple accounts (Gmail, Zoho, custom SMTP) |
| 🔥 **Warmup Engine** | Gradual ramp-up (5→40 emails/day over 14 days) |
| 📬 **Reply Detection** | IMAP monitoring, auto-stop sequences on reply |
| 📊 **Tracking** | Open rates, click tracking, bounce detection |
| ⏰ **Deliverability** | Business hours only, random delays, weekdays mode |
| 🔐 **Secure** | Fernet encryption for all credentials |

---

## 🛠️ CLI Commands

```bash
# Account Management
coldmail account add your@email.com --smtp-host smtp.gmail.com --password "app-password"
coldmail account list
coldmail account test 1

# Campaigns
coldmail campaign create "Q1 Outreach"
coldmail campaign list
coldmail sequence add 1 --step 1 --subject "Quick question" --body "Hi {{first_name}}..."

# Contacts
coldmail import contacts.csv --campaign 1

# Run daemon (sends emails, checks replies)
coldmail run
```

---

## 📁 Project Structure

```
coldmail/
├── backend/
│   ├── app/
│   │   ├── api/          # FastAPI routes
│   │   ├── core/         # Config, database, security
│   │   ├── models/       # SQLAlchemy models
│   │   └── services/     # Business logic
│   ├── cli.py            # Typer CLI
│   └── requirements.txt
└── frontend/
    └── src/
        ├── components/   # Layout, shared components
        └── pages/        # Dashboard, Accounts, Campaigns, etc.
```

---

## 🎨 Frontend Pages

- **Dashboard** - Stats, charts, activity feed
- **Accounts** - Add/test/pause email accounts  
- **Campaigns** - Create campaigns, build sequences
- **Contacts** - Import CSV, manage contacts
- **Analytics** - Performance charts, engagement heatmap

---

## ⚙️ Configuration

Copy `.env.example` to `.env`:

```env
SECRET_KEY=your-secret-key
ENCRYPTION_KEY=generate-with-coldmail-init
DATABASE_URL=sqlite+aiosqlite:///./coldmail.db
TRACKING_DOMAIN=https://track.yourdomain.com
```

---

## 📈 Deliverability Best Practices

1. ✅ Use app-specific passwords (Gmail/Zoho)
2. ✅ Enable warmup for new accounts
3. ✅ Keep daily limit ≤40/account
4. ✅ Send during business hours (9-17)
5. ✅ Add unsubscribe links
6. ✅ Set up SPF/DKIM/DMARC

---

**Built with 💜 FastAPI + React + TailwindCSS**
