# MSO Data RAG System - Database Schema & Architecture

**Project**: Missoula Government Data RAG System
**Date**: 2026-02-26
**Status**: Phase 2 (Scraping) Complete, Phase 3 (Processing) Starting
**Collaborators**: Ted, Matt

---

## Overview

A system to scrape all Missoula County and City government data, extract/chunk documents, generate vector embeddings, and provide RAG (Retrieval Augmented Generation) queries via GraphQL API.

### Data Flow

```
┌──────────────────────────────────────────────────────────────┐
│ RAW DATA (Local Files)                                       │
│ data/raw/                                                    │
│ ├── www.missoulacounty.gov/  (460 docs scraped)             │
│ ├── ci.missoula.mt.us/        (1313 docs being scraped)     │
│ └── url_mapping.csv           (URL→file path index)         │
└──────────────────────────────────────────────────────────────┘
                         │
                         ▼
┌──────────────────────────────────────────────────────────────┐
│ PHASE 3: EXTRACTION & CHUNKING                               │
│ ├─ Extract text from HTML files                             │
│ ├─ Extract text from PDFs (with OCR)                        │
│ └─ Split into 1000-token chunks (200-token overlap)         │
└──────────────────────────────────────────────────────────────┘
                         │
                         ▼
┌──────────────────────────────────────────────────────────────┐
│ VECTOR EMBEDDINGS (OpenAI API)                               │
│ text-embedding-3-small (1536 dimensions)                    │
└──────────────────────────────────────────────────────────────┘
                         │
                         ▼
┌──────────────────────────────────────────────────────────────┐
│ DATABASE (PostgreSQL + pgvector)                             │
│ ├── documents  (metadata only, lean)                        │
│ ├── chunks     (chunked text with token counts)             │
│ ├── embeddings (vectors for similarity search)              │
│ └── scrape_jobs (job tracking)                              │
└──────────────────────────────────────────────────────────────┘
                         │
                         ▼
┌──────────────────────────────────────────────────────────────┐
│ RAG PIPELINE & GRAPHQL API                                   │
│ ├─ Vector similarity search                                 │
│ ├─ Retrieve relevant chunks                                 │
│ ├─ Generate answer with LLM                                 │
│ └─ Return via GraphQL                                       │
└──────────────────────────────────────────────────────────────┘
```

---

## Current Database Schema (PostgreSQL + pgvector)

### **Table 1: documents**
Lightweight metadata for each scraped page/document.

| Column | Type | Notes |
|--------|------|-------|
| `id` | SERIAL PRIMARY KEY | Auto-increment |
| `url` | TEXT UNIQUE | Full URL of scraped page |
| `title` | TEXT | Page title extracted from HTML |
| `document_type` | VARCHAR(100) | news, meeting_minutes, council_document, planning_document, financial_document, page, job_posting |
| `published_date` | TIMESTAMP | Extracted from page (nullable) |
| `meta` | JSONB | Flexible metadata (see below) |
| `scraped_at` | TIMESTAMP | When spider found it |
| `created_at` | TIMESTAMP | When record created |
| `updated_at` | TIMESTAMP | Last update |

**Meta field contents (JSONB):**
```json
{
  "source_domain": "www.missoulacounty.gov",
  "section": "Council",
  "tags": ["news", "council"],
  "downloaded_files": ["file1.pdf", "file2.docx"],
  "local_html_path": "www.missoulacounty.gov/council/index.html"
}
```

**Indexes:**
- `idx_documents_type` on `document_type` (fast filtering by type)
- `idx_documents_published` on `published_date` (date range queries)
- `idx_documents_meta` using GIN on `meta` (JSONB search)

---

### **Table 2: chunks**
Text chunks from extracted documents, 1000 tokens with 200-token overlap.

| Column | Type | Notes |
|--------|------|-------|
| `id` | SERIAL PRIMARY KEY | Auto-increment |
| `document_id` | INTEGER FK | References `documents.id` |
| `text` | TEXT | The actual chunk text (1000 tokens) |
| `chunk_index` | INTEGER | Position in document (0, 1, 2, ...) |
| `token_count` | INTEGER | Actual token count of this chunk |
| `meta` | JSONB | Chunk metadata (page number, section name, etc.) |
| `created_at` | TIMESTAMP | When chunk created |

**Meta field contents (JSONB):**
```json
{
  "page_number": 3,
  "section": "Meeting Minutes",
  "source_file": "data/raw/www.missoulacounty.gov/meetings/2025-02.pdf"
}
```

**Indexes:**
- `idx_chunks_document` on `document_id` (get all chunks for a document)
- `idx_chunks_index` on `chunk_index` (ordering)

**Relationships:**
- One-to-Many with `documents` (delete cascades)
- One-to-One with `embeddings` (delete cascades)

---

### **Table 3: embeddings**
Vector embeddings for each chunk using pgvector extension.

| Column | Type | Notes |
|--------|------|-------|
| `id` | SERIAL PRIMARY KEY | Auto-increment |
| `chunk_id` | INTEGER FK UNIQUE | References `chunks.id` |
| `embedding` | vector(1536) | 1536-dim vector (OpenAI text-embedding-3-small) |
| `model` | VARCHAR(100) | "text-embedding-3-small" |
| `created_at` | TIMESTAMP | When embedding generated |

**Indexes:**
- `idx_embeddings_vector` using HNSW (vector_cosine_ops) (fast similarity search)

**Vector Search Query Example:**
```sql
SELECT chunk_id, text, (embedding <=> query_vector) as distance
FROM embeddings
ORDER BY embedding <=> query_vector
LIMIT 5;
```

---

### **Table 4: scrape_jobs**
Track scraping jobs for monitoring and resumption.

| Column | Type | Notes |
|--------|------|-------|
| `id` | SERIAL PRIMARY KEY | Auto-increment |
| `domain` | VARCHAR(255) | "missoulacounty.gov" or "ci.missoula.mt.us" |
| `status` | VARCHAR(50) | pending, running, completed, failed, interrupted |
| `started_at` | TIMESTAMP | Job start time |
| `completed_at` | TIMESTAMP | Job completion time |
| `pages_scraped` | INTEGER | Count of documents scraped |
| `error_log` | JSONB | Error details if failed |
| `created_at` | TIMESTAMP | Record creation |

**Indexes:**
- `idx_scrape_jobs_domain` on `domain`
- `idx_scrape_jobs_status` on `status`

---

## Entity Relationships

```
documents (1) ──── (N) chunks ──── (1) embeddings
    │
    └── meta contains: local_html_path, tags, downloaded_files

scrape_jobs (independent)
    │
    └── tracks progress of document scraping
```

---

## Data Statistics (As of 2026-02-26)

| Metric | Count | Notes |
|--------|-------|-------|
| Total Documents | ~1,770+ | 460 from County, 1313+ from City (still scraping) |
| Documents by Type | - | news, meeting_minutes, planning_document, etc. |
| Local Files | - | Stored in `data/raw/` nested by domain |
| PDFs Downloaded | TBD | Count after City finishes |
| Chunks (estimated) | 8,000+ | 1000 tokens per chunk × ~5 chunks/doc avg |
| Embeddings (when done) | 8,000+ | One per chunk |

---

## Architecture Decisions

### **Why PostgreSQL + pgvector?**
- ✅ Native vector type for similarity search (HNSW indexes)
- ✅ JSONB for flexible metadata
- ✅ Strong consistency, ACID transactions
- ✅ Full-text search capabilities
- ✅ Self-hosted option (cost-effective)

### **Why store metadata in JSONB?**
- Flexible schema (can add fields without migrations)
- Easy to filter on metadata (GIN indexes)
- Preserves scraped metadata without hard columns

### **Why keep raw files, not store in DB?**
- Avoid duplication (HTML stored + in database)
- Easier to re-extract if needed
- Files can be referenced directly
- Lower database size
- Easy backup/restore

### **Why vector embeddings separate from chunks?**
- Allows batch generation (don't block scraping)
- Regenration possible without losing chunks
- Clean separation of concerns

---

## Phase 3: Processing Pipeline (Next Steps)

### **1. Text Extraction**
- **HTML**: BeautifulSoup to extract main content (remove nav, ads, scripts)
- **PDFs**: pdfplumber for text extraction, pypdf for OCR if needed
- **Output**: Clean text for each document

### **2. Chunking**
- **Tool**: LangChain's RecursiveCharacterTextSplitter
- **Settings**:
  - Chunk size: 1000 tokens
  - Overlap: 200 tokens
  - Separators: `["\n\n", "\n", ". ", " "]`
- **Output**: Populate `chunks` table

### **3. Embedding Generation**
- **Model**: OpenAI `text-embedding-3-small`
- **Dimensions**: 1536
- **Batch**: 100 chunks at a time
- **Cost**: ~$1 per 1M tokens
- **Output**: Populate `embeddings` table

### **4. Database Insertion**
- Insert documents → chunks → embeddings in order
- Skip duplicates (URL-based)
- Track progress in `scrape_jobs`

---

## Phase 4: RAG API Design

### **GraphQL Schema (Proposed)**

```graphql
type Query {
  # Simple text response
  simpleAsk(question: String!): SimpleAnswer

  # Detailed response with sources
  detailedAsk(question: String!, maxSources: Int = 5): DetailedAnswer

  # Direct document search
  searchDocuments(query: String!, limit: Int = 10): [SearchResult]

  # List all documents
  listDocuments(documentType: String, limit: Int = 20): [Document]
}

type Document {
  id: Int!
  url: String!
  title: String!
  documentType: String!
  publishedDate: DateTime
  meta: JSON!
}

type SimpleAnswer {
  answer: String!
  sourceUrls: [String!]!
}

type DetailedAnswer {
  answer: String!
  sources: [Source!]!
  reasoning: String!
  relatedQueries: [String!]!
}

type Source {
  documentId: Int!
  title: String!
  url: String!
  excerpt: String!
  relevanceScore: Float!
}

type SearchResult {
  chunk: Chunk!
  similarity: Float!
}

type Chunk {
  id: Int!
  text: String!
  chunkIndex: Int!
  document: Document!
}
```

---

## Supabase Considerations for Matt

If migrating to Supabase:

### **What transfers directly:**
- ✅ Table schema (documents, chunks, embeddings, scrape_jobs)
- ✅ JSONB metadata fields
- ✅ Vector type (pgvector extension available)
- ✅ All indexes

### **What changes:**
- ✅ Connection string (Supabase provides)
- ✅ Authentication (use Supabase auth)
- ✅ Storage (Supabase has separate file storage for PDFs if needed)
- ✅ Backups (Supabase handles)
- ✅ Scaling (managed by Supabase)

### **Supabase-Specific Features:**
- Real-time subscriptions (optional)
- Built-in PostgreSQL backups
- Vector search via pgvector
- Row-level security (RLS)
- Managed database (no ops overhead)

---

## File Structure

```
/Users/Ted/src/mso_data/
├── data/raw/
│   ├── www.missoulacounty.gov/    ← 460 HTML files nested by path
│   ├── ci.missoula.mt.us/         ← 1313 HTML files nested by path
│   ├── [PDFs in subdirs]/         ← Downloaded PDFs by domain/date
│   └── url_mapping.csv            ← URL to local file path mapping
│
├── shared/
│   ├── models.py                  ← SQLAlchemy ORM definitions
│   ├── database.py                ← Connection management
│   └── config.py                  ← Environment config
│
├── scraper/
│   ├── spiders/
│   │   └── sitemap_spider.py      ← Scrapy spiders
│   ├── pipelines.py               ← LocalMirror, FileDownload, DB storage
│   ├── items.py                   ← Item definitions
│   └── settings.py                ← Scrapy settings
│
├── init.sql                        ← Database schema
├── docker-compose.yml             ← PostgreSQL + pgvector + PGAdmin
├── run_scraper_production.py      ← Production scraper runner
└── view_data.py                   ← View database stats
```

---

## Configuration (Environment Variables)

```bash
# Database
DATABASE_URL=postgresql://mso_user:mso_password@localhost:5432/mso_data

# OpenAI
OPENAI_API_KEY=sk-...

# Scraping
DOWNLOAD_DELAY=3
CONCURRENT_REQUESTS=1
USER_AGENT=MissoulaDataBot/1.0 (+contact@email.com)

# API
API_PORT=8000
API_HOST=0.0.0.0
```

---

## Next Steps

1. ✅ **Phase 2**: Scrape both websites (County done, City in progress)
2. 🔄 **Phase 3**: Extract text + chunk + embed
3. 🔜 **Phase 4**: Build RAG pipeline + GraphQL API
4. 🔜 **Phase 5**: Deploy to cloud (Railway/Supabase)
5. 🔜 **Phase 6**: Build frontend dashboard

---

## Questions for Matt

1. Should we use Supabase or self-hosted PostgreSQL?
2. Any preference on vector search implementation?
3. Authentication/authorization needs?
4. Real-time features needed?
5. Custom metadata fields to add?

---

**Generated**: 2026-02-26
**Last Updated**: During Phase 2 (Scraping)
**Contact**: Ted (original), Matt (collaborator)
