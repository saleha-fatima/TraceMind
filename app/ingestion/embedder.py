
import numpy as np

from functools import lru_cache
from sentence_transformers import SentenceTransformer

from app.config import settings

# Load the model only once per process
# embed_query()	Reuse the same embedding model during retrieval
@lru_cache(maxsize=1)
def get_embedding_model():

    model = SentenceTransformer(
        settings.EMBEDDING_MODEL
    )

    model.max_seq_length = settings.MAX_EMBEDDING_TOKENS

    if (
        model.get_sentence_embedding_dimension()
        != settings.EMBEDDING_DIMENSION
    ):
        raise ValueError("Embedding dimension mismatch")

    return model


def generate_embeddings(texts, show_progress=True):

    if not texts:
        return np.empty(
            (0, settings.EMBEDDING_DIMENSION),
            dtype=np.float32
        )

    model = get_embedding_model()

    embeddings = model.encode(
        texts,
        batch_size=settings.EMBEDDING_BATCH_SIZE,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=show_progress
    )

    return embeddings.astype(np.float32)


def embed_query(query):

    return generate_embeddings(
        [query],
        show_progress=False
    )[0]
