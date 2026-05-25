# 🎯 LeadHunter — Smart Lead Intelligence Platform

A premium lead scraping dashboard with real-time data feed, built with React + FastAPI + Selenium.

---

## 📁 Project Structure

```
leadhunter/
├── backend/
│   ├── main_v2.py        ← FastAPI server (WebSocket + scraper)
│   ├── cities.py         ← India cities DB + fuzzy matching
│   └── requirements.txt  ← Python dependencies
└── frontend/
    ├── src/
    │   ├── App.jsx       ← Main dashboard
    │   ├── App.css       ← Premium styles
    │   ├── index.css     ← Global styles + animations
    │   └── main.jsx      ← Entry point
    ├── index.html
    ├── vite.config.js
    └── package.json
```

---

## 🚀 Setup Guide (Step by Step)

### Step 1 — Backend Setup

```bash
cd backend

# Create virtual environment (recommended)
python -m venv venv
venv\Scripts\activate       # Windows
# source venv/bin/activate  # Mac/Linux

# Install dependencies
pip install -r requirements.txt

# Also install ChromeDriver (match your Chrome version)
pip install webdriver-manager
```

**Edit `main_v2.py` — Update Chrome profile path:**
```python
# Line ~85: change username if needed
profile_path = rf'C:\Users\{username}\AppData\Local\Google\Chrome\User Data'
```
> 💡 If Chrome is running, close it first before starting the scraper.

**Start backend:**
```bash
python main_v2.py
# Server runs on http://localhost:8000
```

---

### Step 2 — Frontend Setup

```bash
cd frontend

npm install
npm run dev
# Opens on http://localhost:3000
```

---

### Step 3 — Use It

1. Open **http://localhost:3000**
2. Make sure backend is running (green "Live" badge top-right)
3. Select **keyword** → **city** → **platform**
4. Click **Start Search**
5. Chrome opens automatically, searches Google with smart dorks
6. Data flows into the table in real-time
7. Click **Download CSV** when done

---

## 🔍 Google Dork Templates Used

| Platform       | Dork Pattern |
|----------------|-------------|
| Instagram      | `site:instagram.com "keyword" "city" bio OR contact OR email` |
| LinkedIn       | `site:linkedin.com/in "keyword" "city" email OR contact` |
| WhatsApp       | `site:chat.whatsapp.com "keyword" "city"` |
| Google Maps    | `"keyword" near "city" India site:maps.google.com` |
| OLX            | `site:olx.in "keyword" "city" mobile OR contact` |
| IndiaMart      | `site:indiamart.com "keyword" "city" contact OR mobile` |
| JustDial       | `site:justdial.com "keyword" "city"` |
| …and 15 more   | Full list in `main_v2.py` → `DORK_TEMPLATES` |

---

## 📊 Data Extracted (Per Lead)

| Field        | Description |
|--------------|-------------|
| Platform     | Where it was found |
| Name/Title   | Extracted from URL/page |
| 📱 Mobile    | 10-digit cleaned Indian number |
| ✉️ Email     | Validated email address |
| 🌐 Website   | Business website |
| 🔗 Social    | Instagram/FB/LinkedIn profile |
| 💬 Group/WA  | WhatsApp group or Telegram link |
| 📍 City      | Your selected city |
| 🕐 Time      | Scraped at (HH:MM:SS) |

---

## ⚙️ Configuration

**Change max pages scraped** (in `main_v2.py`):
```python
pages = int(msg.get("pages", 3))   # default 3 pages = ~30 results
```

**Add new platform dork** (in `DORK_TEMPLATES` dict):
```python
"new_platform": 'site:example.com "{keyword}" "{city}" contact',
```

**Chrome profile path** (Windows default):
```
C:\Users\<YourName>\AppData\Local\Google\Chrome\User Data
```

---

## 🛠️ Troubleshooting

| Issue | Fix |
|-------|-----|
| "Cannot connect to backend" | Run `python main_v2.py` first |
| Chrome doesn't open | Make sure `chromedriver` version matches Chrome |
| Chrome opens but no data | CAPTCHA may have appeared — solve manually in the Chrome window |
| "Profile in use" error | Close all Chrome windows before starting |
| Cities API fails | City input still works — just type and proceed |

---

## 🔧 Tech Stack

- **Frontend**: React 18 + Vite, Syne + Inter fonts, CSS animations
- **Backend**: FastAPI, Uvicorn, WebSockets
- **Scraper**: Selenium (Chrome), human-like delays, random scrolling
- **Data**: Regex extraction (phone, email, links), deduplication, CSV export
- **City DB**: 200+ India cities with fuzzy matching (difflib)

---

*Built for legitimate business lead research. Use responsibly.*
