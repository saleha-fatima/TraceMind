
from functools import lru_cache

from transformers import AutoTokenizer
from langchain_core.documents import Document
from langchain_text_splitters import (
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter
)

from app.config import settings


@lru_cache(maxsize=1)
def get_tokenizer():

    return AutoTokenizer.from_pretrained(
        settings.EMBEDDING_MODEL
    )


def count_tokens(text):

    return len(
        get_tokenizer().encode(
            text,
            add_special_tokens=False,
            truncation=False
        )
    )


header_splitter = MarkdownHeaderTextSplitter(
    headers_to_split_on=[
        ("#", "h1"),
        ("##", "h2"),
        ("###", "h3"),
        ("####", "h4"),
        ("#####", "h5"),
        ("######", "h6")
    ],
    strip_headers=True
)


def get_section_path(metadata):

    headings = []

    for key in ["h1", "h2", "h3", "h4", "h5", "h6"]:

        if metadata.get(key):
            headings.append(metadata[key])

    return " > ".join(headings)


def split_section(content, prefix):

    tokenizer = get_tokenizer()

    special_tokens = (
        tokenizer.num_special_tokens_to_add(pair=False)
    )

    available_tokens = (
        settings.MAX_EMBEDDING_TOKENS
        - count_tokens(prefix)
        - special_tokens
        - 8
    )

    chunk_size = min(
        settings.CHUNK_SIZE,
        available_tokens
    )

    if chunk_size <= 0:
        raise ValueError("Section heading exceeds token budget")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=min(
            settings.CHUNK_OVERLAP,
            chunk_size // 4
        ),
        length_function=count_tokens,
        separators=["\n\n", "\n", " ", ""]
    )

    if count_tokens(content) <= chunk_size:
        return [content]

    return splitter.split_text(content)


def chunk_document(document):

    source_type = document.metadata["source_type"]

    if source_type == "historical_incident":

        sections = [
            Document(
                page_content=document.page_content,
                metadata={}
            )
        ]

    else:

        sections = header_splitter.split_text(
            document.page_content
        )

    processed_chunks = []

    for section in sections:

        section_path = get_section_path(
            section.metadata
        )

        prefix = f"Document: {document.metadata['title']}"

        if section_path:
            prefix += f"\nSection: {section_path}"

        prefix += "\n\n"

        content_parts = split_section(
            section.page_content,
            prefix
        )

        for content in content_parts:

            enriched_content = prefix + content

            token_count = len(
                get_tokenizer().encode(
                    enriched_content,
                    add_special_tokens=True,
                    truncation=False
                )
            )

            if token_count > settings.MAX_EMBEDDING_TOKENS:

                raise ValueError(
                    f"Chunk exceeds embedding token limit: "
                    f"{token_count}"
                )

            index = len(processed_chunks)

            document_id = document.metadata["document_id"]

            metadata = {
                **document.metadata,
                **section.metadata,
                "section_path": section_path,
                "chunk_id": f"{document_id}_{index:04d}",
                "chunk_index": index,
                "token_count": token_count
            }

            processed_chunks.append(
                Document(
                    page_content=enriched_content,
                    metadata=metadata
                )
            )

    for chunk in processed_chunks:

        chunk.metadata["total_chunks"] = len(
            processed_chunks
        )

    return processed_chunks


def chunk_all_documents(documents):

    all_chunks = []

    for document in documents:

        all_chunks.extend(
            chunk_document(document)
        )

    return all_chunks
