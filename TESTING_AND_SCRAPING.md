# Testing and Scraping Guide

This guide explains how to test and run the web scraper independently outside of Claude Code.

## Prerequisites

Before scraping, make sure:

1. **Virtual environment activated**
   ```bash
   source .venv/bin/activate
   ```

2. **Docker containers running** (in another terminal)
   ```bash
   docker-compose up
   # or use the startup script:
   ./start_services.sh
   ```

3. **Database initialized**
   ```bash
   python test_db_connection.py
   ```

## Phase 1: Testing

### Run the Complete Test Suite

This tests everything before you run the full scraper:

```bash
python scraper_test.py
```

**What it tests:**
1. ✅ Database connection
2. ✅ All database tables exist
3. ✅ Scrapy is installed
4. ✅ Spider syntax is valid
5. ✅ Small test scrape (3 pages)
6. ✅ Data was saved to database

**Expected output:**
```
╔════════════════════════════════════════════════════════════════════════════════╗
║  MSO DATA RAG - Scraper Testing Suite                                        ║
╚════════════════════════════════════════════════════════════════════════════════╝

✅ Database Connection
✅ Database Tables
✅ Scrapy Installation
✅ Spider Syntax
✅ Small Test Scrape (added 1 new documents)
✅ View Scraped Data

TEST SUMMARY
✅ PASS  Database Connection
✅ PASS  Database Tables
✅ PASS  Scrapy Installation
✅ PASS  Spider Syntax
✅ PASS  Small Test Scrape
✅ PASS  View Scraped Data

6/6 tests passed
✅ All tests passed! Scraper is ready for production.
```

### If Tests Fail

#### Database Connection Error
```
❌ Database connection failed
```
**Fix:** Make sure Docker is running
```bash
docker-compose up
```
Then wait 10 seconds and try again.

#### Spider Syntax Error
```
❌ Spider check failed
```
**Fix:** Check spider files for syntax errors
```bash
cat scraper/spiders/missoula_county.py | head -50
```

#### Scrape Failed
```
❌ Spider failed with return code
```
**Fix:**
1. Check if website is accessible: `curl https://www.missoulacounty.gov/`
2. Check Scrapy settings in `scraper/settings.py`
3. Look at logs in `logs/` directory

---

## Phase 2: Test Different Spider Configurations

### Test with Different Page Counts

```bash
# Test with 1 page (fastest)
scrapy crawl missoula_county -s CLOSESPIDER_PAGECOUNT=1

# Test with 5 pages
scrapy crawl missoula_county -s CLOSESPIDER_PAGECOUNT=5

# Test with 10 pages
scrapy crawl missoula_county -s CLOSESPIDER_PAGECOUNT=10

# Test with 50 pages
scrapy crawl missoula_county -s CLOSESPIDER_PAGECOUNT=50
```

### Test with Different Delays

```bash
# Slower crawling (5 second delays)
scrapy crawl missoula_county -s DOWNLOAD_DELAY=5 -s CLOSESPIDER_PAGECOUNT=5

# Faster crawling (2 second delays) - not recommended
scrapy crawl missoula_county -s DOWNLOAD_DELAY=2 -s CLOSESPIDER_PAGECOUNT=5
```

### Test City Spider

```bash
# Test City scraper
scrapy crawl missoula_city -s CLOSESPIDER_PAGECOUNT=5
```

---

## Phase 3: Monitoring Scraping Progress

### View Database in Real-Time

While scraper is running in one terminal, in another terminal:

```bash
source .venv/bin/activate

# View documents being added
python view_data.py

# Or check the count periodically
watch -n 5 'python view_data.py'
```

### Monitor Spider Output

**Important log messages to watch for:**

```
[scrapy.spiders] INFO: Scraped: <Page Title> (news)
```
✅ Good - page was successfully scraped

```
Duplicate item found: <URL>
```
⚠️ OK - this URL was already scraped (skipped)

```
[scrapy.core.engine] INFO: Spider closed (closespider_pagecount)
```
✅ Good - spider stopped at page limit

```
ERROR: <message>
```
❌ Problem - check what went wrong

---

## Phase 4: Full Production Scrape

### Before Starting

1. Check you have enough disk space
   ```bash
   df -h
   ```
   You need at least 5 GB free

2. Close other heavy applications
   - Web browsers with many tabs
   - IDEs, video players, etc.

3. Verify Docker is running
   ```bash
   docker-compose ps
   ```

### Run Full Scrape - County

```bash
# No page limit - will scrape everything
scrapy crawl missoula_county
```

**Expected time:** 2-4 hours depending on:
- Number of pages on website (~1000-5000)
- Size of PDFs to download
- Internet speed

**Monitor in separate terminal:**
```bash
# Check progress every 30 seconds
while true; do
    count=$(psql -U mso_user -d mso_data -t -c "SELECT COUNT(*) FROM documents")
    echo "Documents in database: $count"
    sleep 30
done
```

### Run Full Scrape - City

```bash
# After county is done
scrapy crawl missoula_city
```

---

## Phase 5: Verify Results

### Quick Stats

```bash
python view_data.py
```

### Database Query

```bash
source .venv/bin/activate
python << 'EOF'
from shared.database import get_db_session
from shared.models import Document

with get_db_session() as db:
    total = db.query(Document).count()

    by_type = db.query(
        Document.document_type,
        __import__('sqlalchemy').func.count()
    ).group_by(Document.document_type).all()

    print(f"\n📊 Total Documents: {total}\n")
    print("Documents by Type:")
    for doc_type, count in sorted(by_type, key=lambda x: x[1], reverse=True):
        print(f"  {doc_type:20s}: {count:4d}")

    # Show recent documents
    recent = db.query(Document).order_by(Document.created_at.desc()).limit(3).all()
    print(f"\nRecent Documents:")
    for doc in recent:
        print(f"  - {doc.title[:60]}")
        print(f"    {doc.url}")
EOF
```

### Check Downloaded Files

```bash
# Count downloaded files
find data/raw -type f | wc -l

# See storage usage
du -sh data/raw/

# List PDF files
find data/raw -name "*.pdf" | head -20
```

---

## Troubleshooting

### Problem: Spider Hangs/Freezes

**Symptom:** No "Scraped:" messages for 5+ minutes

**Solution:**
```bash
# Kill the spider
Ctrl+C

# Try with slower delay
scrapy crawl missoula_county -s DOWNLOAD_DELAY=5 -s CLOSESPIDER_PAGECOUNT=10
```

### Problem: Getting 429 Too Many Requests

**Symptom:** Error message about "429"

**Solution:**
```bash
# Increase delay
scrapy crawl missoula_county -s DOWNLOAD_DELAY=10

# Or run during off-peak hours (2-6 AM)
```

### Problem: Out of Memory

**Symptom:** Python crashes or gets slow

**Solution:**
```bash
# Reduce concurrent requests (already set to 1, but double check)
# Limit the number of pages
scrapy crawl missoula_county -s CLOSESPIDER_PAGECOUNT=100

# Or restart and resume (will skip duplicates automatically)
```

### Problem: Database Connection Lost

**Symptom:** "psycopg2.OperationalError: could not connect to server"

**Solution:**
```bash
# Restart Docker
docker-compose down
docker-compose up

# Wait 10 seconds then try again
sleep 10
scrapy crawl missoula_county -s CLOSESPIDER_PAGECOUNT=5
```

### Problem: "Spider not found" Error

**Symptom:** "Error: Spider not found: missoula_county"

**Solution:**
```bash
# Make sure you're in the right directory
cd /Users/Ted/src/mso_data

# Check spider files exist
ls scraper/spiders/

# Verify syntax
scrapy check missoula_county
```

---

## Performance Tips

### To Speed Up Scraping (Carefully!)

```bash
# Minimum safe delay (not recommended - may get blocked)
scrapy crawl missoula_county -s DOWNLOAD_DELAY=2

# Enable HTTP compression (automatic, but verify)
scrapy crawl missoula_county -s COMPRESSION_ENABLED=True
```

**⚠️ WARNING:** Faster scraping = higher chance of getting blocked!

### To Avoid Getting Blocked

```bash
# Recommended: slower crawling
scrapy crawl missoula_county -s DOWNLOAD_DELAY=5

# Or scrape during off-peak hours (midnight - 6 AM)
# Schedule with: crontab -e

# Use randomized delays (already enabled)
# Check in scraper/settings.py: RANDOMIZE_DOWNLOAD_DELAY = True
```

---

## Scheduling (Advanced)

### Run Scraper on Schedule (Mac/Linux)

```bash
# Edit crontab
crontab -e

# Add these lines to scrape at 2 AM daily
0 2 * * * cd /Users/Ted/src/mso_data && source .venv/bin/activate && scrapy crawl missoula_county -s CLOSESPIDER_PAGECOUNT=100

# Scrape city at 3 AM
0 3 * * * cd /Users/Ted/src/mso_data && source .venv/bin/activate && scrapy crawl missoula_city -s CLOSESPIDER_PAGECOUNT=100
```

---

## Summary: Testing Workflow

1. **Run tests first:**
   ```bash
   python scraper_test.py
   ```

2. **If all pass, test small scrape:**
   ```bash
   scrapy crawl missoula_county -s CLOSESPIDER_PAGECOUNT=10
   ```

3. **Check data:**
   ```bash
   python view_data.py
   ```

4. **When confident, run full scrape:**
   ```bash
   scrapy crawl missoula_county
   scrapy crawl missoula_city
   ```

5. **Monitor progress:**
   ```bash
   # In another terminal
   watch -n 30 'python view_data.py'
   ```

---

## Next Phase: Document Processing

Once scraping is complete, we move to Phase 3:
- Extract text from PDFs
- Chunk documents into 1000-token pieces
- Generate embeddings

This prepares the data for RAG (Retrieval Augmented Generation).

See `IMPLEMENTATION_PLAN.md` Phase 3 for details.
