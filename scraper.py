#!/usr/bin/env python3
"""
Content Scraper for Tech/AI/Emerging Tech
Scrapes Reddit, X (Twitter), and Threads for trending content
Author: Chase + Cortana
"""

import os
import json
import time
import sqlite3
import logging
import requests
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from typing import List, Optional, Dict
from pathlib import Path
import re

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/Users/cortana/.openclaw/workspace/projects/content-scraper/scraper.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class ContentItem:
    """Represents a scraped content item"""
    id: str
    platform: str  # reddit, x, threads
    title: str
    content: str
    author: str
    url: str
    score: int
    comment_count: int
    created_utc: datetime
    subreddit: Optional[str] = None  # For Reddit
    hashtags: List[str] = None
    
    def __post_init__(self):
        if self.hashtags is None:
            self.hashtags = []

class Database:
    """SQLite database for storing scraped content"""
    
    def __init__(self, db_path: str = "/Users/cortana/.openclaw/workspace/projects/content-scraper/content.db"):
        self.db_path = db_path
        self.init_db()
    
    def init_db(self):
        """Initialize database tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS content (
                id TEXT PRIMARY KEY,
                platform TEXT NOT NULL,
                title TEXT,
                content TEXT,
                author TEXT,
                url TEXT,
                score INTEGER DEFAULT 0,
                comment_count INTEGER DEFAULT 0,
                created_utc TIMESTAMP,
                subreddit TEXT,
                hashtags TEXT,
                scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                processed BOOLEAN DEFAULT FALSE
            )
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_platform ON content(platform)
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_created ON content(created_utc)
        ''')
        
        conn.commit()
        conn.close()
        logger.info("Database initialized")
    
    def insert_content(self, item: ContentItem) -> bool:
        """Insert content item, return True if new, False if duplicate"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT OR IGNORE INTO content 
                (id, platform, title, content, author, url, score, comment_count, created_utc, subreddit, hashtags)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                item.id,
                item.platform,
                item.title,
                item.content,
                item.author,
                item.url,
                item.score,
                item.comment_count,
                item.created_utc.isoformat(),
                item.subreddit,
                json.dumps(item.hashtags) if item.hashtags else '[]'
            ))
            
            is_new = cursor.rowcount > 0
            conn.commit()
            return is_new
            
        except Exception as e:
            logger.error(f"Error inserting content: {e}")
            return False
        finally:
            conn.close()
    
    def get_unprocessed(self, limit: int = 50) -> List[Dict]:
        """Get unprocessed content items"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM content 
            WHERE processed = FALSE 
            ORDER BY score DESC, created_utc DESC
            LIMIT ?
        ''', (limit,))
        
        columns = [description[0] for description in cursor.description]
        items = [dict(zip(columns, row)) for row in cursor.fetchall()]
        
        conn.close()
        return items
    
    def mark_processed(self, content_id: str):
        """Mark content as processed"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE content SET processed = TRUE WHERE id = ?
        ''', (content_id,))
        
        conn.commit()
        conn.close()

class RedditScraper:
    """Scraper for Reddit content"""
    
    TARGET_SUBREDDITS = [
        'technology',
        'artificial',
        'MachineLearning',
        'singularity',
        'futurology',
        'startups',
        'webdev',
        'programming',
        'OpenAI',
        'LocalLLaMA',
        'AutoGPT',
        'SaaS'
    ]
    
    def __init__(self, db: Database):
        self.db = db
        self.headers = {
            'User-Agent': 'ContentResearchBot/1.0 (by /u/chaseblokblok)'
        }
    
    def fetch_subreddit(self, subreddit: str, sort: str = 'hot', limit: int = 25) -> List[ContentItem]:
        """Fetch posts from a subreddit"""
        url = f"https://www.reddit.com/r/{subreddit}/{sort}.json?limit={limit}"
        
        try:
            response = requests.get(url, headers=self.headers, timeout=30)
            response.raise_for_status()
            data = response.json()
            
            items = []
            for post in data['data']['children']:
                post_data = post['data']
                
                item = ContentItem(
                    id=f"reddit_{post_data['id']}",
                    platform='reddit',
                    title=post_data['title'],
                    content=post_data.get('selftext', '')[:2000],
                    author=post_data['author'],
                    url=f"https://reddit.com{post_data['permalink']}",
                    score=post_data['score'],
                    comment_count=post_data['num_comments'],
                    created_utc=datetime.fromtimestamp(post_data['created_utc']),
                    subreddit=subreddit
                )
                
                items.append(item)
            
            logger.info(f"Fetched {len(items)} posts from r/{subreddit}")
            return items
            
        except Exception as e:
            logger.error(f"Error fetching r/{subreddit}: {e}")
            return []
    
    def scrape(self) -> int:
        """Scrape all target subreddits, return count of new items"""
        new_count = 0
        
        for subreddit in self.TARGET_SUBREDDITS:
            items = self.fetch_subreddit(subreddit)
            
            for item in items:
                if self.db.insert_content(item):
                    new_count += 1
            
            # Rate limiting - be nice to Reddit
            time.sleep(2)
        
        logger.info(f"Reddit scrape complete: {new_count} new items")
        return new_count

class ContentAnalyzer:
    """Analyze and summarize scraped content"""
    
    TECH_KEYWORDS = [
        'ai', 'artificial intelligence', 'llm', 'gpt', 'claude', 'gemini',
        'machine learning', 'neural network', 'automation', 'startup',
        'saas', 'web3', 'crypto', 'blockchain', 'emerging tech',
        'breakthrough', 'innovation', 'launch', 'release', 'announced'
    ]
    
    def __init__(self, db: Database):
        self.db = db
    
    def extract_hashtags(self, text: str) -> List[str]:
        """Extract hashtags from text"""
        hashtags = re.findall(r'#\w+', text)
        return [h.lower() for h in hashtags]
    
    def is_tech_related(self, text: str) -> bool:
        """Check if content is tech-related based on keywords"""
        text_lower = text.lower()
        return any(keyword in text_lower for keyword in self.TECH_KEYWORDS)
    
    def score_viral_potential(self, item: Dict) -> int:
        """Score content for viral potential (0-100)"""
        score = 0
        
        # Engagement score (up to 40 points)
        item_score = item.get('score', 0)
        comments = item.get('comment_count', 0)
        
        if item_score > 1000:
            score += 40
        elif item_score > 500:
            score += 30
        elif item_score > 100:
            score += 20
        elif item_score > 50:
            score += 10
        
        # Comment engagement (up to 20 points)
        if comments > 100:
            score += 20
        elif comments > 50:
            score += 15
        elif comments > 20:
            score += 10
        
        # Recency bonus (up to 20 points)
        try:
            created = datetime.fromisoformat(item['created_utc'])
            hours_old = (datetime.now() - created).total_seconds() / 3600
            if hours_old < 6:
                score += 20
            elif hours_old < 24:
                score += 15
            elif hours_old < 48:
                score += 10
        except:
            pass
        
        # Tech relevance (up to 20 points)
        title = item.get('title', '')
        content = item.get('content', '')
        combined = f"{title} {content}"
        
        keyword_matches = sum(1 for kw in self.TECH_KEYWORDS if kw in combined.lower())
        score += min(20, keyword_matches * 2)
        
        return score
    
    def get_top_stories(self, limit: int = 10) -> List[Dict]:
        """Get top stories with viral potential scores"""
        items = self.db.get_unprocessed(limit=100)
        
        # Score each item
        scored_items = []
        for item in items:
            item['viral_score'] = self.score_viral_potential(item)
            scored_items.append(item)
        
        # Sort by viral score
        scored_items.sort(key=lambda x: x['viral_score'], reverse=True)
        
        return scored_items[:limit]
    
    def generate_daily_digest(self) -> str:
        """Generate a daily digest of top tech stories"""
        top_stories = self.get_top_stories(limit=10)
        
        if not top_stories:
            return "No new stories found today."
        
        digest = f"""# Daily Tech Digest — {datetime.now().strftime('%Y-%m-%d')}

## 🔥 Top {len(top_stories)} Stories

"""
        
        for i, story in enumerate(top_stories, 1):
            platform = story['platform'].upper()
            title = story['title'][:100] + "..." if len(story['title']) > 100 else story['title']
            score = story['score']
            comments = story['comment_count']
            url = story['url']
            
            digest += f"""### {i}. [{title}]({url})
**Platform:** {platform} | **Score:** {score} | **Comments:** {comments}

{story['content'][:300]}...

---

"""
            
            # Mark as processed
            self.db.mark_processed(story['id'])
        
        return digest

def main():
    """Main entry point"""
    logger.info("Starting content scraper...")
    
    # Initialize components
    db = Database()
    reddit = RedditScraper(db)
    analyzer = ContentAnalyzer(db)
    
    # Run scrapers
    reddit_new = reddit.scrape()
    
    # Generate digest
    digest = analyzer.generate_daily_digest()
    
    # Save digest
    digest_path = f"/Users/cortana/.openclaw/workspace/projects/content-scraper/digests/{datetime.now().strftime('%Y-%m-%d')}_digest.md"
    os.makedirs(os.path.dirname(digest_path), exist_ok=True)
    
    with open(digest_path, 'w') as f:
        f.write(digest)
    
    logger.info(f"Digest saved to {digest_path}")
    print(digest)
    
    return digest

if __name__ == "__main__":
    main()
