-- We'll initially use exact vector search because our dataset is small.
--later we'll introduce HNSW and compare retrieval approaches
CREATE EXTENSION IF NOT EXISTS vector;


-- Original documents and historical incidents

CREATE TABLE IF NOT EXISTS documents (
    document_id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    source_type TEXT NOT NULL
        CHECK (source_type IN (
            'technical_documentation',
            'historical_incident'
        )),
    source TEXT NOT NULL,
    url TEXT,
    content TEXT NOT NULL,
    content_hash TEXT NOT NULL,
    metadata JSONB NOT NULL DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);


-- Searchable chunks and their embeddings

CREATE TABLE IF NOT EXISTS chunks (
    chunk_id TEXT PRIMARY KEY,

    document_id TEXT NOT NULL
        REFERENCES documents(document_id)
        ON DELETE CASCADE,

    chunk_index INTEGER NOT NULL,
    content TEXT NOT NULL,
    embedding VECTOR(384) NOT NULL,

    created_at TIMESTAMPTZ DEFAULT NOW(),

    UNIQUE(document_id, chunk_index)
);


-- Structured application logs

CREATE TABLE IF NOT EXISTS application_logs (
    log_id TEXT PRIMARY KEY,
    timestamp TIMESTAMPTZ NOT NULL,
    service TEXT NOT NULL,
    level TEXT NOT NULL,
    message TEXT NOT NULL,
    request_id TEXT,
    error_code TEXT,
    synthetic BOOLEAN NOT NULL DEFAULT FALSE
);


-- Document filtering indexes

CREATE INDEX IF NOT EXISTS idx_documents_source
ON documents(source);

CREATE INDEX IF NOT EXISTS idx_documents_source_type
ON documents(source_type);


-- Log investigation indexes
-- here we have used composite indexing that is to add two or more columns index together on the table
CREATE INDEX IF NOT EXISTS idx_logs_service_timestamp
ON application_logs(service, timestamp DESC);

CREATE INDEX IF NOT EXISTS idx_logs_timestamp
ON application_logs(timestamp DESC);

CREATE INDEX IF NOT EXISTS idx_logs_request_id
ON application_logs(request_id);

CREATE INDEX IF NOT EXISTS idx_logs_error_code
ON application_logs(error_code);

CREATE INDEX IF NOT EXISTS idx_logs_level
ON application_logs(level);

CREATE INDEX IF NOT EXISTS idx_chunks_embedding_hnsw
ON chunks
USING hnsw (embedding vector_cosine_ops)
WITH (
    m = 16,
    ef_construction = 64
);