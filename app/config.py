"""centralize our configurations instead of repeatedly loading environment variables across different modules."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

# TODO: REMOVE KEYS FROM HERE BEFORE PUSHING CODE ON GIT
class Settings(BaseSettings):
    DATABASE_URL: str
    OPENAI_API_KEY: str
    LLM_MODEL: str = "gpt-4.1-mini"
    EMBEDDING_MODEL: str = ("sentence-transformers/all-MiniLM-L6-v2")
    RERANKER_MODEL: str = (  #smallest model used because of cpu usage
        "cross-encoder/ms-marco-MiniLM-L-6-v2")
    EMBEDDING_DIMENSION: int = 384
    EMBEDDING_BATCH_SIZE: int = 32
    CHUNK_SIZE: int = 200
    CHUNK_OVERLAP: int = 30  #These represented characters.
    MAX_EMBEDDING_TOKENS: int = 256
    MAX_AGENT_ITERATIONS: int = 5  #Maximum rounds of tool execution
    MAX_AGENT_TOOL_CALLS: int = 10  #Maximum individual tool executions
    MAX_RETRIEVAL_RETRIES: int = 2
    HNSW_EF_SEARCH: int = 100
    DENSE_TOP_K: int = 20
    SPARSE_TOP_K: int = 20
    RRF_TOP_K: int = 15
    RRF_K: int = 60
    FINAL_TOP_K: int = 5
    RERANKER_BATCH_SIZE: int = 16  #corss encoder ranking batch size
    RERANKER_MAX_LENGTH: int = 512
    USE_RERANKING: bool = False  #based on the results benchmark that its not increasing precision or recall and just increasing the latency
    CORRECTIVE_TOP_K_INCREMENT: int = 3  #for corrective retrieval
    MAX_CONTEXT_CHUNKS: int = 15
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


    #guardrails
    MAX_QUERY_LENGTH: int = 4000
    ENABLE_INJECTION_CHECK: bool = True
    ENABLE_SECRET_CHECK: bool = True

    #output guardrails
    ENABLE_OUTPUT_GUARDRAILS: bool = True
    ENABLE_SEMANTIC_VALIDATION: bool = True
    MAX_VALIDATION_CONTEXT_CHARS: int = 60000

    EVALUATION_LLM_MODEL: str = "gpt-4.1-mini"
    EVALUATION_EMBEDDING_MODEL: str = "text-embedding-3-small"

#lru_cache: Avoid repeatedly creating settings objects.
@lru_cache
def get_settings():
    return Settings()


settings = get_settings()
