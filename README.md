# Content Scraper for Tech/AI News

Scrapes Reddit, X (Twitter), and Threads for trending tech/AI/emerging tech content.

## Setup

1. **Add SSH key to GitHub:**
   - Copy your public key: `cat ~/.ssh/id_ed25519.pub`
   - Go to GitHub → Settings → SSH and GPG Keys → New SSH Key
   - Paste and save

2. **Install Python dependencies:**
   ```bash
   cd /Users/cortana/.openclaw/workspace/projects/content-scraper
   pip3 install -r requirements.txt
   ```

3. **Test the scraper:**
   ```bash
   python3 scraper.py
   ```

## Features

- **Reddit Scraper:** Monitors 12 tech/AI subreddits for hot content
- **Database:** SQLite storage with duplicate detection
- **Scoring Algorithm:** Ranks content by viral potential (engagement + recency + tech relevance)
- **Daily Digest:** Auto-generates markdown digest of top stories

## Architecture

```
┌─────────────┐     ┌──────────┐     ┌──────────────┐
│   Reddit    │────▶│ Database │────▶│   Analyzer   │
│  Scraper    │     │  (SQLite)│     │ (Viral Score)│
└─────────────┘     └──────────┘     └──────────────┘
                                            │
                                            ▼
                                    ┌──────────────┐
                                    │Daily Digest  │
                                    │(Markdown)    │
                                    └──────────────┘
```

## Next Steps

- [ ] Add X (Twitter) API integration
- [ ] Add Threads scraping (requires browser automation)
- [ ] Create script generator for talking head videos
- [ ] Set up cron job for auto-scraping

## Files

- `scraper.py` — Main scraper and analyzer
- `requirements.txt` — Python dependencies
- `content.db` — SQLite database (auto-created)
- `digests/` — Daily digest markdown files
- `scraper.log` — Runtime logs
