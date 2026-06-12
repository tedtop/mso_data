# Missoula Government Data RAG System

A weekend project to scrape Missoula County and City government data, build a RAG system with vector embeddings, and expose it via a GraphQL API.

## Current Status (paused)

This project is **paused**, not finished. Here's what actually exists:

- ✅ **Scraper works** (`scraper/`) — has collected ~2.2GB / 1,568 documents
  (HTML pages + PDFs) from missoulacounty.gov, ci.missoula.mt.us, and other
  Missoula-area government sites into `data/raw/` (gitignored, local only).
- ⚠️ **Scrape is incomplete** — the city site crawl was cut off by a 6-hour
  timeout, not a real failure. See [`CLAUDE.md`](./CLAUDE.md) for details and
  the plan to re-run it with more storage.
- ❌ **RAG pipeline, document processor, embeddings, and GraphQL API are not
  implemented** (`api/`, `processor/`, `embedder/`, `migrations/` are empty
  stubs). The architecture/quick-start below describes the *original plan*,
  not the current state.

For the full picture — why the scrape stopped early, and the future
direction (extracting structured insights like financial data and business
opportunities from the scraped documents instead of a plain RAG/file
browser) — see [`CLAUDE.md`](./CLAUDE.md).

## Overview

This system collects all government documents (city plans, council meeting minutes, PDFs, etc.) from Missoula County and City websites, processes them into searchable chunks with vector embeddings, and provides a GraphQL API for querying with semantic understanding.

**Architecture**:
- **Local**: Web scraper → Document processor → Embedding generator (Python/Scrapy)
- **Cloud**: PostgreSQL + pgvector ↔ GraphQL API (FastAPI + Strawberry)

**Timeline**: Weekend project (22-30 hours)
**Cost**: ~$13/month ongoing (~$3 LLM + $10 hosting)

## Quick Start

### 1. Prerequisites

- Python 3.11+
- Docker & Docker Compose (for local PostgreSQL)
- Poetry (for dependency management)
- OpenAI API key (for embeddings and chat)

### 2. Setup Local Environment

```bash
# Navigate to project directory
cd /Users/Ted/src/mso_data

# Create Python virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Copy environment variables
cp .env.example .env
# Edit .env and add your OpenAI API key
```

### 3. Start Local Database

```bash
# Start PostgreSQL + pgvector in Docker
docker-compose up -d

# Verify database is running
docker-compose ps

# Access PGAdmin at http://localhost:5050
# Email: admin@mso.local
# Password: admin
```

### 4. Initialize Database

```bash
# Create tables and indexes
python -m shared.database
```

## Project Structure

```
mso_data/
├── scraper/              # Web scraping with Scrapy
│   ├── spiders/         # Spider definitions
│   ├── settings.py      # Scrapy configuration
│   └── pipelines.py     # Data processing pipelines
├── processor/            # Document processing
│   ├── extractors/      # PDF, HTML, document extraction
│   ├── chunker.py       # Text chunking logic
│   └── metadata_extractor.py
├── embedder/            # Vector embedding generation
│   └── embedding_generator.py
├── api/                 # GraphQL API
│   ├── main.py          # FastAPI + Strawberry entry point
│   ├── schema.py        # GraphQL schema
│   ├── resolvers.py     # Query resolvers
│   └── rag_pipeline.py  # RAG orchestration
├── shared/              # Shared utilities
│   ├── config.py        # Configuration management
│   ├── models.py        # SQLAlchemy models
│   └── database.py      # Database connection
├── data/                # Local data storage
│   ├── raw/             # Scraped HTML/PDFs
│   ├── processed/       # Extracted text
│   └── chunks/          # Chunked documents
├── docker-compose.yml   # Local PostgreSQL setup
├── pyproject.toml       # Python dependencies
├── .env.example         # Environment variable template
└── IMPLEMENTATION_PLAN.md # Detailed implementation guide
```

## Implementation Phases

### Phase 1: Setup & Infrastructure ✅
- [x] Create project structure
- [x] Create pyproject.toml with dependencies
- [x] Create docker-compose.yml for PostgreSQL + pgvector
- [x] Create .env.example template
- [ ] Test local database connection
- [ ] Set up Railway and cloud database

### Phase 2: Web Scraper
- [ ] Initialize Scrapy project
- [ ] Create Missoula County spider
- [ ] Create Missoula City spider
- [ ] Implement respectful crawling

### Phase 3: Document Processing
- [ ] Implement PDF extractor
- [ ] Implement HTML extractor
- [ ] Implement document chunking

### Phase 4: Embedding & Database
- [ ] Create embedding generator
- [ ] Bulk insert to cloud database
- [ ] Test vector search

### Phase 5: RAG Implementation
- [ ] Build RAG pipeline
- [ ] Integrate LLM API
- [ ] Test question answering

### Phase 6: GraphQL API
- [ ] Create GraphQL schema
- [ ] Implement resolvers
- [ ] Test API locally

### Phase 7: Cloud Deployment
- [ ] Containerize API
- [ ] Deploy to Railway
- [ ] Test production

### Phase 8: Polish & Documentation
- [ ] Setup scheduling
- [ ] Complete documentation
- [ ] Final testing

## Development Commands

```bash
# Activate virtual environment
source .venv/bin/activate

# Install/update dependencies
pip install -r requirements.txt
pip install <package>

# Run tests (when available)
pytest

# Start API server
uvicorn api.main:app --reload

# Access GraphQL playground
# http://localhost:8000/graphql

# Database: PGAdmin
# http://localhost:5050
```

## Database Connection

**Local (Docker)**:
```
postgresql://mso_user:mso_password@localhost:5432/mso_data
```

**Cloud (Railway)** - Add after setup:
```
See CLOUD_DATABASE_URL in .env
```

## Configuration

All settings are in `.env` (based on `.env.example`):

- `LOCAL_DATABASE_URL` - Local PostgreSQL connection
- `CLOUD_DATABASE_URL` - Cloud PostgreSQL connection (Railway)
- `OPENAI_API_KEY` - OpenAI API key
- `USER_AGENT` - Web scraper user agent
- `RAG_CONTEXT_CHUNKS` - Number of chunks for RAG context

## Cost Estimate

### Monthly Costs
- **PostgreSQL (Railway)**: $5
- **API Server (Railway)**: $5
- **OpenAI Embeddings**: $0.06
- **OpenAI Chat (gpt-4o-mini)**: $3.15
- **Total**: ~$13/month

### Cost Optimization
- Use smaller chunks (800 tokens vs 1000)
- Limit context to 3 chunks instead of 5
- Cache common queries
- Consider Anthropic Claude Haiku for cheaper inference

## Key Features

✅ **Respectful Web Scraping**
- 3-second delays between requests
- Robots.txt compliance
- Single concurrent request
- Exponential backoff on errors

✅ **Efficient Document Processing**
- PDF text extraction (pdfplumber)
- HTML content extraction (BeautifulSoup)
- Recursive text chunking with overlap
- Metadata preservation

✅ **Vector Search**
- OpenAI embeddings (text-embedding-3-small)
- pgvector for similarity search
- HNSW indexes for fast retrieval

✅ **RAG Pipeline**
- Query embedding generation
- Semantic similarity search
- Context-aware LLM responses
- Source citations

✅ **GraphQL API**
- Simple and detailed query options
- Human-friendly and machine-friendly responses
- Flexible querying for future dashboard

## Next Steps

1. Complete local database setup
2. Initialize Scrapy project
3. Create spiders for Missoula websites
4. Test scraping and document processing
5. Deploy to Railway

## Troubleshooting

**Database connection error**:
```bash
docker-compose down
docker-compose up -d
docker-compose logs postgres
```

**Poetry dependency conflict**:
```bash
poetry update
poetry lock
```

**Port already in use**:
```bash
# Check ports 5432, 5050, 8000
lsof -i :5432
# Kill if needed: kill -9 <PID>
```

## Resources

- [Implementation Plan](./IMPLEMENTATION_PLAN.md) - Detailed phase-by-phase guide
- [Scrapy Documentation](https://docs.scrapy.org/)
- [LangChain Documentation](https://python.langchain.com/)
- [Strawberry GraphQL](https://strawberry.rocks/)
- [pgvector Documentation](https://github.com/pgvector/pgvector)
- [Railway Documentation](https://docs.railway.app/)

## License

MIT

## Contact

For questions or issues, see the implementation plan for detailed troubleshooting.
