def format_context(chunks):
    formatted_chunks = []
    for chunk in chunks:
        metadata = chunk.get("metadata") or {}
        formatted_chunks.append(f"Chunk ID: {chunk['chunk_id']}\n"
                                f"Title: {chunk['title']}\n"
                                f"Source: {chunk['source']}\n"
                                f"Source Type: {chunk['source_type']}\n"
                                f"Synthetic: {metadata.get('synthetic', False)}\n"
                                f"URL: {chunk.get('url') or 'N/A'}\n"
                                f"Content:\n{chunk['content']}")
    return "\n\n---\n\n".join(formatted_chunks)
