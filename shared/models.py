"""
SQLAlchemy models for the MSO Data RAG system.
Defines the database schema for documents, chunks, and embeddings.
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, TIMESTAMP, ForeignKey, JSON, func
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from pgvector.sqlalchemy import Vector

Base = declarative_base()


class Document(Base):
    """
    Represents a scraped document from Missoula County or City websites.
    """

    __tablename__ = "documents"

    id = Column(Integer, primary_key=True)
    url = Column(Text, unique=True, nullable=False, index=True)
    title = Column(Text, nullable=False)
    document_type = Column(String(100), index=True)
    published_date = Column(TIMESTAMP, index=True)
    content = Column(Text)
    raw_html = Column(Text)
    meta = Column(JSON, index=True)
    scraped_at = Column(TIMESTAMP, default=datetime.utcnow)
    created_at = Column(TIMESTAMP, default=datetime.utcnow)
    updated_at = Column(TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    chunks = relationship("Chunk", back_populates="document", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Document(id={self.id}, title={self.title[:50]})>"


class Chunk(Base):
    """
    Represents a chunk of a document after text extraction and splitting.
    Each document is split into multiple chunks with overlap.
    """

    __tablename__ = "chunks"

    id = Column(Integer, primary_key=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), index=True)
    text = Column(Text, nullable=False)
    chunk_index = Column(Integer, nullable=False)
    token_count = Column(Integer)
    meta = Column(JSON)
    created_at = Column(TIMESTAMP, default=datetime.utcnow)

    # Relationships
    document = relationship("Document", back_populates="chunks")
    embedding = relationship(
        "Embedding", back_populates="chunk", uselist=False, cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Chunk(id={self.id}, document_id={self.document_id}, chunk_index={self.chunk_index})>"


class Embedding(Base):
    """
    Stores vector embeddings for document chunks.
    Uses pgvector for efficient vector similarity search.
    """

    __tablename__ = "embeddings"

    id = Column(Integer, primary_key=True)
    chunk_id = Column(Integer, ForeignKey("chunks.id", ondelete="CASCADE"), unique=True)
    embedding = Column(Vector(1536))  # OpenAI text-embedding-3-small dimension
    model = Column(String(100), nullable=False)
    created_at = Column(TIMESTAMP, default=datetime.utcnow)

    # Relationships
    chunk = relationship("Chunk", back_populates="embedding")

    def __repr__(self) -> str:
        return f"<Embedding(id={self.id}, chunk_id={self.chunk_id}, model={self.model})>"


class ScrapeJob(Base):
    """
    Tracks scraping jobs for monitoring and debugging.
    Useful for understanding scraping progress and errors.
    """

    __tablename__ = "scrape_jobs"

    id = Column(Integer, primary_key=True)
    domain = Column(String(255), nullable=False, index=True)
    status = Column(String(50), nullable=False, index=True)  # pending, running, completed, failed
    started_at = Column(TIMESTAMP)
    completed_at = Column(TIMESTAMP)
    pages_scraped = Column(Integer, default=0)
    error_log = Column(JSON)
    created_at = Column(TIMESTAMP, default=datetime.utcnow)

    def __repr__(self) -> str:
        return f"<ScrapeJob(id={self.id}, domain={self.domain}, status={self.status})>"
