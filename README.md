# 🔍 Content Scraper

Reddit tech/AI scraper with viral scoring algorithm. Finds trending stories for content creation.

## 🎯 What It Does

- Scrapes 12 tech subreddits
- Ranks content by viral potential
- Generates daily digest
- Stores in SQLite database

## 🚀 Usage

```bash
# Run scraper
python3 scraper.py

# View digest
cat digests/$(date +%Y-%m-%d)_digest.md

# Query database
sqlite3 content.db "SELECT * FROM content ORDER BY score DESC LIMIT 10;"
```

## 📊 Subreddits Monitored

- r/technology
- r/artificial
- r/MachineLearning
- r/singularity
- r/futurology
- r/startups
- r/webdev
- r/programming
- r/OpenAI
- r/LocalLLaMA
- r/AutoGPT
- r/SaaS

## 🧮 Viral Scoring

Posts ranked by:
- Engagement (upvotes, comments)
- Recency (hours old)
- Tech relevance (AI/tech keywords)
- Comment velocity

## 📁 Output

```
content.db              # SQLite database
digests/                # Daily markdown digests
scraper.log             # Runtime logs
```

## 🛠️ Setup

```bash
pip3 install requests
python3 scraper.py
```

## 🎯 Integration

This feeds into:
- **Daily Content Bot** — 7:30 AM X/Threads posts
- **Mega Bot** — `/leads` command
- Your content pipeline

## ⏰ Automation

Runs daily at **7:00 AM** via cron:
```bash
0 7 * * * cd /content-scraper && python3 scraper.py
```

---
Find viral content automatically ⚡
