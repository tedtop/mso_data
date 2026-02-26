# Web Scraper Guide

This document explains how to run the web scrapers for Missoula County and City data.

## Quick Start

### 1. Activate Virtual Environment
```bash
cd /Users/Ted/src/mso_data
source .venv/bin/activate
```

### 2. Test with Limited Pages (Recommended First)
```bash
# Test County scraper with 5 pages
scrapy crawl missoula_county -a CLOSESPIDER_PAGECOUNT=5

# Test City scraper with 5 pages
scrapy crawl missoula_city -a CLOSESPIDER_PAGECOUNT=5

# Or use the run script
python run_scraper.py county --max-pages 5
```

### 3. Monitor Progress
Watch the terminal for:
- ✅ Green messages = successful scrape
- ⚠️ Yellow warnings = errors or limits
- 📊 Stats at end = pages scraped, items dropped, etc.

### 4. Check Database
```bash
# View what was scraped
sqlite3 data/raw/*.db
# Or via PostgreSQL
psql -U mso_user -d mso_data -c "SELECT count(*) FROM documents"
```

### 5. Full Production Run
```bash
# County only
scrapy crawl missoula_county

# City only
scrapy crawl missoula_city

# Both (sequentially)
python run_scraper.py both
```

## Scraper Settings

### Respectful Crawling (Built-in)
- **Delay**: 3 seconds between requests
- **Concurrent**: 1 request at a time
- **Robots.txt**: Fully respected
- **User-Agent**: `MissoulaDataBot/1.0`
- **Autothrottle**: Automatically slows down if server is slow

### Configuration
Edit `.env` to adjust:
```
DOWNLOAD_DELAY=3          # Seconds between requests
CONCURRENT_REQUESTS=1     # Requests per domain
```

Or modify `scraper/settings.py` directly.

## Spider Details

### Missoula County Spider
- **Domain**: https://www.missoulacounty.gov/
- **Follows**: All links on county website
- **Extracts**: Pages, PDFs, documents, file links
- **Categorizes**: Pages by type (meeting_minutes, planning_document, etc.)

### Missoula City Spider
- **Domain**: https://www.ci.missoula.mt.us/
- **Follows**: All links on city website
- **Extracts**: Pages, PDFs, council documents
- **Categorizes**: Pages by type

## Data Pipeline

Each scraped page goes through:
1. **DuplicateCheckPipeline** - Skip if already scraped
2. **FileDownloadPipeline** - Download PDFs and documents
3. **DataCleaningPipeline** - Normalize titles, dates, tags
4. **DatabaseStoragePipeline** - Save to PostgreSQL

## Troubleshooting

### Spider Not Starting
```bash
# Check Scrapy config
scrapy check

# Check database connection
python test_db_connection.py
```

### Too Many Files Being Downloaded
Edit `scraper/pipelines.py` FileDownloadPipeline to filter file types:
```python
# Only download specific file types
ALLOWED_EXTENSIONS = ['.pdf', '.docx', '.xlsx']
```

### Server Blocking Requests
- Spider automatically backs off (see autothrottle)
- Increase DOWNLOAD_DELAY in `.env`
- Change User-Agent in `.env`
- Scrape during off-peak hours (2-6 AM)

### Memory Running Out
Limit pages:
```bash
scrapy crawl missoula_county -a CLOSESPIDER_PAGECOUNT=100
```

### PostgreSQL Connection Error
```bash
# Verify database is running
docker-compose ps

# Restart if needed
docker-compose down -v
docker-compose up -d
```

## Monitoring Scraping

### Check Database for Scraped Data
```bash
# Count documents
psql -U mso_user -d mso_data << EOF
SELECT document_type, COUNT(*) FROM documents GROUP BY document_type;
EOF

# View recent documents
psql -U mso_user -d mso_data << EOF
SELECT title, document_type, created_at FROM documents ORDER BY created_at DESC LIMIT 10;
EOF
```

### Check Raw Files
```bash
# Count downloaded files
find data/raw -type f | wc -l

# List PDFs
find data/raw -name "*.pdf" | head -20
```

## Performance Notes

**Testing Mode** (max_pages=10):
- ~30-60 seconds total
- 10 pages + associated PDFs
- Good for verifying scraper works

**Small Run** (max_pages=100):
- ~5-10 minutes
- ~100 pages
- ~50-200 PDFs (depends on site)
- ~100 MB storage

**Medium Run** (max_pages=500):
- ~30-60 minutes
- ~500 pages
- ~500+ PDFs
- ~500 MB storage

**Full Production** (no limit):
- Several hours
- Several thousand pages
- Thousands of PDFs
- 1-5 GB storage

## Cost Considerations

### OpenAI Embeddings (Phase 4)
- Cost: $0.02 per 1M tokens
- For 1000 documents × 1000 tokens = ~$0.02

### Bandwidth
- Most government sites have no bandwidth limits
- We use 3-second delays (respectful)
- Total bandwidth: ~50-500 MB depending on run size

## Next Steps

1. **Test with 10 pages**: Verify scraper works
2. **Review data in database**: Check quality of extracted content
3. **Adjust selectors if needed**: If content not being extracted properly
4. **Run full production**: Scrape all data
5. **Move to Phase 3**: Process documents into chunks

## FAQ

**Q: Why so slow (3 second delays)?**
A: Respectful crawling. Servers appreciate it and won't block us.

**Q: Can I run both spiders at same time?**
A: Not recommended (would violate rate limits). Run sequentially.

**Q: How do I know scraper is working?**
A: Watch the console for "Scraped:" messages and check database.

**Q: What if a spider crashes?**
A: It will resume from where it left off (duplicates are skipped).

**Q: Can I scrape specific sections only?**
A: Edit spider to modify `start_urls` or add filters to LinkExtractor.

## Advanced: Custom Scraping

### Scrape Only Specific Section
```python
# In spider, modify start_urls
start_urls = ["https://www.ci.missoula.mt.us/city-council/"]
```

### Download Only PDFs
```python
# In spider, modify LinkExtractor deny rules
deny=[r"(?!\.pdf)"],  # Only follow PDF links
```

### Change Request Delay
```bash
# Via command line
scrapy crawl missoula_county -a DOWNLOAD_DELAY=5
```

### Add Custom Header
```python
# In spider process_request
request.headers['X-Custom-Header'] = 'value'
```

## Resources

- [Scrapy Documentation](https://docs.scrapy.org/)
- [CSS Selectors](https://www.w3schools.com/cssref/css_selectors.asp)
- [XPath Tutorial](https://www.w3schools.com/xml/xpath_intro.asp)
- [Government Scraping Best Practices](https://github.com/unitedstates/congress-members)
