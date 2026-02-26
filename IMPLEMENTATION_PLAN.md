# Missoula Government Data RAG System - Implementation Plan

## Overview
Build a web scraping + RAG system to collect all Missoula County/City government data (city plans, council meetings, PDFs, documents) and deploy a cloud-hosted GraphQL API for querying with a chatbot.

**Timeline**: Weekend project (22-30 hours over 3 days)
**Cost**: ~$25-30 first month, ~$13/month ongoing

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      LOCAL LAPTOP                            │
│  Web Scraper → Document Processor → Embedding Generator     │
│  (Python/Scrapy)   (PDF/HTML)        (OpenAI API)           │
└──────────────────────┬───────────────────────────────────────┘
                       │ Push data to cloud
                       ▼
┌─────────────────────────────────────────────────────────────┐
│                      CLOUD (Railway)                         │
│  PostgreSQL + pgvector  ←→  GraphQL API (FastAPI)          │
│  (Vector search)            (Strawberry)                    │
└──────────────────────▲───────────────────────────────────────┘
                       │
                       │ GraphQL queries
              ┌────────┴────────┐
              │  Future Frontend │
              │   Dashboard      │
              └──────────────────┘
```

## Tech Stack

**Local Scraping & Processing**:
- Python 3.11
- Scrapy (web crawling with robots.txt compliance)
- PyPDF2/pdfplumber (PDF extraction)
- LangChain (document chunking)
- OpenAI API (embeddings: text-embedding-3-small)

**Cloud Infrastructure**:
- Railway (hosting - $10/month)
- PostgreSQL + pgvector (vector database)
- FastAPI + Strawberry GraphQL (API server)
- OpenAI API (chatbot: gpt-4o-mini - ~$3/month)

## Implementation Phases

### Phase 1: Setup & Infrastructure (2-3 hours)
**Goal**: Get local and cloud databases running

1. **Project initialization**
   - Create Python virtual environment
   - Install Poetry for dependency management
   - Initialize git repository
   - Create `.gitignore` (exclude `.env`, `data/`, `__pycache__/`)

2. **Local database setup**
   - Create `docker-compose.yml` with PostgreSQL + pgvector
   - Start local database: `docker-compose up -d`
   - Verify pgvector extension installed

3. **Cloud database setup**
   - Sign up for Railway (https://railway.app)
   - Create PostgreSQL instance with pgvector
   - Note connection string for `.env`

4. **Environment configuration**
   - Create `.env` from `.env.example`
   - Add OpenAI API key
   - Add local and cloud database URLs

**Verification**: Can connect to both local and cloud databases

### Phase 2: Web Scraper (4-5 hours)
**Goal**: Respectfully scrape Missoula County/City websites

5. **Scrapy project setup**
   ```bash
   scrapy startproject scraper
   ```
   - Configure `settings.py` for respectful crawling:
     - `DOWNLOAD_DELAY = 3` (3 seconds between requests)
     - `CONCURRENT_REQUESTS = 1`
     - `ROBOTSTXT_OBEY = True`
     - Custom User-Agent with contact email

6. **Spider implementation**
   - Create `spiders/missoula_county.py`
     - Target: https://www.missoulacounty.us/
     - Extract: HTML pages, PDF links, document links
   - Create `spiders/missoula_city.py`
     - Target: https://www.ci.missoula.mt.us/
     - Extract: Meeting minutes, agendas, city plans

7. **Pipeline implementation**
   - File download pipeline (save PDFs/docs to `data/raw/`)
   - Data cleaning pipeline (remove scripts, styles)
   - Metadata extraction (URL, date, document type)

8. **Test scraping**
   - Run spider on limited pages first: `scrapy crawl missoula_county -s CLOSESPIDER_PAGECOUNT=10`
   - Verify robots.txt compliance
   - Check scraped data quality in `data/raw/`

**Verification**: Successfully scraped 10+ pages with PDFs downloaded, no IP blocking

### Phase 3: Document Processing (3-4 hours)
**Goal**: Convert raw HTML/PDFs into clean, chunked text

9. **Extractor implementation**
   - Create `processor/extractors/pdf_extractor.py`
     - Use pdfplumber for robust PDF text extraction
     - Handle multi-column layouts, tables
   - Create `processor/extractors/html_extractor.py`
     - Use BeautifulSoup to extract main content
     - Remove navigation, headers, footers
   - Create `processor/metadata_extractor.py`
     - Extract document dates, titles, categories

10. **Chunking implementation**
    - Create `processor/chunker.py`
    - Use LangChain's RecursiveCharacterTextSplitter:
      - Chunk size: 1000 tokens
      - Overlap: 200 tokens (preserves context)
      - Separators: `["\n\n", "\n", ". ", " "]`
    - Preserve metadata in each chunk

11. **Test processing**
    - Process sample PDFs from `data/raw/`
    - Verify chunk quality (readable, coherent)
    - Check metadata extraction accuracy
    - Save to `data/chunks/`

**Verification**: Clean chunks with metadata in `data/chunks/`, 1000 tokens each with 200 token overlap

### Phase 4: Embedding & Database (3-4 hours)
**Goal**: Generate embeddings and store in cloud database

12. **Database models**
    - Create `shared/models.py` with SQLAlchemy models:
      - `Document` (url, title, content, metadata)
      - `Chunk` (text, chunk_index, document_id)
      - `Embedding` (vector, chunk_id, model)
    - Create Alembic migration
    - Run migration on cloud database

13. **Embedding generator**
    - Create `embedder/embedding_generator.py`
    - OpenAI API integration (text-embedding-3-small)
    - Batch processing (100 chunks at a time)
    - Retry logic with exponential backoff

14. **Database insertion**
    - Create bulk insert script
    - Insert: documents → chunks → embeddings
    - Add progress tracking (tqdm)

15. **Test pipeline**
    - Run end-to-end: scrape → process → embed → store
    - Verify data in cloud database
    - Test vector search query:
      ```sql
      SELECT * FROM embeddings
      ORDER BY embedding <=> '[query_vector]'
      LIMIT 5;
      ```

**Verification**: Cloud database contains documents, chunks, and embeddings; vector search returns relevant results

### Phase 5: RAG Implementation (4-5 hours)
**Goal**: Build RAG pipeline for answering questions

16. **RAG pipeline**
    - Create `api/rag_pipeline.py`
    - Query flow:
      1. Generate query embedding
      2. Vector similarity search (top 5 chunks)
      3. Retrieve chunk text + metadata
      4. Construct context for LLM

17. **LLM integration**
    - OpenAI API setup (gpt-4o-mini for cost efficiency)
    - Prompt engineering:
      ```
      Context: [retrieved chunks with sources]
      Question: [user question]
      Instructions: Answer based on context, cite sources
      ```
    - Parse response and extract citations

18. **Test RAG**
    - Test queries:
      - "What are the property taxes for 523 Stephens Ave?"
      - "What city initiatives relate to housing?"
      - "When is the next city council meeting?"
    - Verify source citations are accurate
    - Tune: chunk count (3-7), temperature (0.2-0.5)

**Verification**: RAG answers questions accurately with proper source citations

### Phase 6: GraphQL API (3-4 hours)
**Goal**: Build GraphQL API for querying the RAG system

19. **API framework setup**
    - Create `api/main.py` with FastAPI
    - Add Strawberry GraphQL router
    - Configure CORS for future frontend
    - Add health check endpoint

20. **Schema implementation**
    - Create `api/schema.py`:
      ```graphql
      type Query {
        simpleAsk(question: String!): SimpleAnswer
        detailedAsk(question: String!, maxSources: Int): DetailedAnswer
        searchDocuments(query: String!, limit: Int): [SearchResult]
        listDocuments(documentType: String, limit: Int): [Document]
      }
      ```
    - Create `api/resolvers.py` with resolver functions
    - Implement both human-friendly and machine-friendly responses

21. **Test API locally**
    - Start server: `uvicorn api.main:app --reload`
    - Test queries in GraphQL playground (http://localhost:8000/graphql)
    - Test example query:
      ```graphql
      query {
        simpleAsk(question: "What are the current zoning laws?") {
          answer
          sourceUrls
        }
      }
      ```

**Verification**: GraphQL API responds correctly to all query types with proper data

### Phase 7: Cloud Deployment (2-3 hours)
**Goal**: Deploy API to Railway for always-on access

22. **API deployment**
    - Create `Dockerfile`:
      - Base: `python:3.11-slim`
      - Install dependencies via Poetry
      - Expose port 8000
      - CMD: `uvicorn api.main:app --host 0.0.0.0 --port 8000`
    - Push to GitHub repository
    - Connect Railway to GitHub repo
    - Configure environment variables in Railway dashboard
    - Deploy and get public URL

23. **Test production**
    - Test API at Railway URL
    - Verify database connectivity
    - Check LLM API calls work
    - Monitor logs for errors

**Verification**: API accessible at public URL, queries work end-to-end in production

### Phase 8: Polish & Documentation (2-3 hours)
**Goal**: Make system maintainable and document for future use

24. **Scheduling setup**
    - Option A: Local cron job for weekly scraping
    - Option B: Railway cron job (if supported)
    - Create scraping script that runs full pipeline

25. **Documentation**
    - Update README.md:
      - Project overview
      - Setup instructions
      - API documentation
      - Example queries
      - Cost breakdown
    - Document GraphQL schema
    - Add inline code comments

26. **Final testing**
    - End-to-end test: scrape → process → embed → query
    - Test 10+ diverse queries
    - Verify cost estimates (check OpenAI dashboard)
    - Load test API (100 requests)

**Verification**: System works end-to-end, documented, costs match estimates

## Critical Files to Create

### Core Application Files
1. `scraper/spiders/missoula_county.py` - County website spider
2. `scraper/spiders/missoula_city.py` - City website spider
3. `scraper/settings.py` - Scrapy configuration (rate limiting, user agent)
4. `processor/chunker.py` - Document chunking logic
5. `processor/extractors/pdf_extractor.py` - PDF text extraction
6. `processor/extractors/html_extractor.py` - HTML content extraction
7. `embedder/embedding_generator.py` - OpenAI embedding generation
8. `shared/models.py` - SQLAlchemy database models
9. `api/schema.py` - GraphQL schema definition
10. `api/resolvers.py` - GraphQL resolver functions
11. `api/rag_pipeline.py` - RAG orchestration logic
12. `api/main.py` - FastAPI application entry point
13. `api/database.py` - Database connection and queries

### Configuration Files
14. `docker-compose.yml` - Local PostgreSQL setup
15. `Dockerfile` - API containerization for Railway
16. `pyproject.toml` - Python dependencies (Poetry)
17. `.env.example` - Environment variable template
18. `alembic.ini` - Database migration configuration
19. `migrations/env.py` - Alembic environment setup

### Documentation
20. `README.md` - Project documentation
21. `.gitignore` - Git ignore rules

## Directory Structure

```
/Users/Ted/src/mso_data/
├── scraper/
│   ├── spiders/
│   │   ├── missoula_county.py
│   │   └── missoula_city.py
│   ├── settings.py
│   └── pipelines.py
├── processor/
│   ├── extractors/
│   │   ├── pdf_extractor.py
│   │   ├── html_extractor.py
│   │   └── doc_extractor.py
│   ├── chunker.py
│   └── metadata_extractor.py
├── embedder/
│   ├── embedding_generator.py
│   └── batch_processor.py
├── api/
│   ├── main.py
│   ├── schema.py
│   ├── resolvers.py
│   ├── database.py
│   └── rag_pipeline.py
├── shared/
│   ├── models.py
│   ├── config.py
│   └── utils.py
├── migrations/
│   └── alembic/
├── data/
│   ├── raw/           # Scraped HTML/PDFs
│   ├── processed/     # Extracted text
│   └── chunks/        # Chunked documents
├── docker-compose.yml
├── Dockerfile
├── pyproject.toml
├── .env
├── .env.example
├── .gitignore
└── README.md
```

## Database Schema

### Tables
```sql
documents
├── id (PK)
├── url (unique)
├── title
├── document_type
├── published_date
├── content
├── metadata (JSONB)
└── created_at

chunks
├── id (PK)
├── document_id (FK)
├── text
├── chunk_index
├── token_count
└── metadata (JSONB)

embeddings
├── id (PK)
├── chunk_id (FK)
├── embedding (vector(1536))
├── model
└── created_at
```

### Key Indexes
- Vector similarity: `HNSW index on embeddings.embedding`
- Document type: `B-tree index on documents.document_type`
- Metadata: `GIN index on documents.metadata`

## GraphQL Schema

### Query Types

```graphql
# Human-friendly (simple response for display)
query SimpleQuestion {
  simpleAsk(question: "How much are property taxes for 523 Stephens Ave?") {
    answer
    sourceUrls
  }
}

# Machine-friendly (detailed response for dashboard)
query DetailedQuestion {
  detailedAsk(
    question: "What city initiatives relate to housing?"
    maxSources: 10
  ) {
    answer
    reasoning
    sources {
      documentId
      title
      url
      excerpt
      relevanceScore
      publishedDate
    }
    relatedQueries
  }
}

# Direct document search
query SearchDocuments {
  searchDocuments(
    query: "zoning changes"
    documentType: "meeting_minutes"
    limit: 10
  ) {
    chunk {
      text
      document {
        title
        url
        publishedDate
      }
    }
    similarity
  }
}

# List all documents
query ListDocuments {
  listDocuments(
    documentType: "city_plan"
    limit: 20
  ) {
    id
    title
    url
    publishedDate
    documentType
  }
}
```

## Scraping Strategy (Avoiding IP Blocks)

### Respectful Crawling Settings
- **Delay**: 3 seconds between requests (randomized 2-5 seconds)
- **Concurrency**: 1 request at a time
- **User-Agent**: `MissoulaDataBot/1.0 (+https://yoursite.com; contact@email.com)`
- **Robots.txt**: Fully compliant
- **Rate limiting**: Exponential backoff on errors
- **Timing**: Scrape during off-peak hours (2am-6am)

### Error Handling
- Respect 429 (Too Many Requests) - stop immediately
- Exponential backoff on 5xx errors
- Cache responses to avoid re-fetching

## Cost Breakdown

### Initial Costs
- Embeddings (50,000 chunks): **$1.00** (one-time)
- Railway setup: **$0** (free trial)
**Total initial: ~$1**

### Monthly Recurring Costs
- **LLM API** (OpenAI):
  - Query embeddings: $0.06/month
  - GPT-4o-mini generation: $3.15/month
  - **Subtotal: $3.21/month**

- **Infrastructure** (Railway):
  - PostgreSQL: $5/month
  - API Server: $5/month
  - **Subtotal: $10/month**

**Total monthly: ~$13/month**

### Cost Optimization
- Use smaller chunk size (800 tokens instead of 1000)
- Limit context to 3 chunks instead of 5
- Cache common queries
- Use Anthropic Claude Haiku for cheaper inference (alternative)

## Verification Checklist

### After Phase 2 (Scraping)
- [ ] Scraped 100+ pages from Missoula County site
- [ ] Scraped 100+ pages from Missoula City site
- [ ] Downloaded 50+ PDFs
- [ ] No IP blocking or errors
- [ ] Data saved to `data/raw/`

### After Phase 3 (Processing)
- [ ] PDFs extracted to readable text
- [ ] HTML cleaned and extracted
- [ ] Documents chunked into ~1000 token pieces
- [ ] Metadata extracted (dates, titles, URLs)
- [ ] Chunks saved to `data/chunks/`

### After Phase 4 (Embeddings)
- [ ] Cloud database contains 1000+ documents
- [ ] 5000+ chunks in database
- [ ] 5000+ embeddings generated
- [ ] Vector search query returns relevant results

### After Phase 5 (RAG)
- [ ] RAG pipeline answers test questions accurately
- [ ] Sources are cited correctly
- [ ] Response quality is good (coherent, relevant)

### After Phase 6 (API)
- [ ] GraphQL playground accessible at localhost:8000/graphql
- [ ] `simpleAsk` query works
- [ ] `detailedAsk` query works
- [ ] `searchDocuments` query works
- [ ] `listDocuments` query works

### After Phase 7 (Deployment)
- [ ] API accessible at Railway public URL
- [ ] Database connectivity works in production
- [ ] LLM API calls work in production
- [ ] No errors in Railway logs

### After Phase 8 (Polish)
- [ ] README.md completed
- [ ] Scraping scheduler configured
- [ ] 10+ diverse test queries work end-to-end
- [ ] Costs verified (OpenAI dashboard)

## Success Metrics

### Data Collection
- **Target**: 5,000-10,000 documents scraped
- **Coverage**: City plans, council meetings, agendas, PDFs
- **Quality**: 95%+ successfully processed

### RAG Performance
- **Accuracy**: 80%+ of test questions answered correctly
- **Relevance**: Top 3 sources are relevant to query
- **Speed**: <3 seconds per query response

### API Performance
- **Uptime**: 99%+ (Railway SLA)
- **Latency**: <500ms for simple queries
- **Throughput**: 100+ requests/minute

### Cost Efficiency
- **Total monthly cost**: <$20
- **Cost per query**: <$0.05

## Potential Challenges & Solutions

### Challenge 1: Website structure changes
**Solution**: Use flexible CSS selectors, implement error logging, schedule periodic reviews

### Challenge 2: Large PDFs crash processor
**Solution**: Stream processing, limit PDF size, use pymupdf for better performance

### Challenge 3: Vector search returns irrelevant results
**Solution**: Tune chunk size (try 800-1200 tokens), add metadata filters, experiment with hybrid search

### Challenge 4: OpenAI rate limits
**Solution**: Implement exponential backoff, batch processing, use tier 2 API access

### Challenge 5: Database storage fills up
**Solution**: Implement deduplication, archive old documents, use compression

## Next Steps After Weekend

1. **Incremental scraping**: Only scrape new/changed content
2. **Multiple LLM support**: Add Anthropic Claude option
3. **Advanced metadata**: Extract entities (names, dates, places)
4. **Search filters**: Filter by date range, document type
5. **Admin dashboard**: Web UI to manage scraping, view stats
6. **Webhook notifications**: Alert when new documents arrive
7. **Property tax lookup**: Special handler for property queries
8. **Mobile app**: Build React Native app for mobile access

## Summary

This plan delivers a production-quality RAG system for Missoula government data in a weekend timeframe. The architecture balances simplicity (weekend scope) with scalability (cloud-hosted, modular design).

**Key advantages**:
- Respectful scraping avoids IP blocking
- Cloud hosting ensures always-on availability
- GraphQL provides flexible querying for dashboard
- Cost-effective (~$13/month)
- Extensible for future features

**Expected timeline**: 22-30 hours over Friday evening + Saturday + Sunday
**Expected cost**: ~$25-30 first month, ~$13/month ongoing
**Expected data**: 5,000-10,000 documents, 50,000+ chunks
