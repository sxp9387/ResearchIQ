import chromadb

from pypdf import PdfReader
from sentence_transformers import SentenceTransformer


# --------------------------------
# CHROMA DATABASE SETUP
# --------------------------------

CHROMA_PATH = "./chroma_db"

client = chromadb.PersistentClient(
    path=CHROMA_PATH
)

collection = client.get_or_create_collection(
    name="research_papers"
)


# --------------------------------
# EMBEDDING MODEL - LAZY LOADING
# --------------------------------

# Do NOT load the SentenceTransformer model
# when the backend first starts.
#
# It will only load when PDF processing or
# semantic search actually needs it.

embedding_model = None


def get_embedding_model():
    """
    Load the embedding model only when it is
    needed for the first time.

    After loading, the same model stays in
    memory and is reused.
    """

    global embedding_model

    if embedding_model is None:

        print("Loading embedding model...")

        embedding_model = SentenceTransformer(
            "all-MiniLM-L6-v2"
        )

        print("Embedding model loaded.")

    return embedding_model


# --------------------------------
# EXTRACT TEXT FROM PDF
# --------------------------------

def extract_text_from_pdf(pdf_path: str):
    """
    Extract readable text from every page
    of a PDF file.
    """

    reader = PdfReader(pdf_path)

    text_parts = []

    for page in reader.pages:

        page_text = page.extract_text()

        if page_text:
            text_parts.append(page_text)

    return "\n".join(text_parts)


# --------------------------------
# SPLIT TEXT INTO CHUNKS
# --------------------------------

def chunk_text(
    text: str,
    chunk_size: int = 1000,
    overlap: int = 200
):
    """
    Split research-paper text into overlapping
    chunks so semantic search can retrieve
    smaller relevant passages.
    """

    if not text:
        return []

    if chunk_size <= 0:
        raise ValueError(
            "chunk_size must be greater than 0."
        )

    if overlap < 0:
        raise ValueError(
            "overlap cannot be negative."
        )

    if overlap >= chunk_size:
        raise ValueError(
            "overlap must be smaller than chunk_size."
        )

    chunks = []

    start = 0
    text_length = len(text)

    while start < text_length:

        end = min(
            start + chunk_size,
            text_length
        )

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        # Stop after the final chunk.
        if end >= text_length:
            break

        start += chunk_size - overlap

    return chunks


# --------------------------------
# STORE PDF IN CHROMADB
# --------------------------------

def store_pdf(
    pdf_path: str,
    paper_id: int
):
    """
    Extract text from an uploaded PDF,
    split it into chunks, generate embeddings,
    and store everything in ChromaDB.
    """

    # Extract PDF text.
    text = extract_text_from_pdf(
        pdf_path
    )

    if not text.strip():
        raise ValueError(
            "No readable text was found in the PDF."
        )

    # Break the paper into smaller passages.
    chunks = chunk_text(text)

    if not chunks:
        raise ValueError(
            "No text chunks could be created from the PDF."
        )

    # Lazy-load the model here.
    model = get_embedding_model()

    # Generate vector embeddings for all chunks.
    embeddings = model.encode(
        chunks,
        show_progress_bar=False
    ).tolist()

    ids = []
    metadatas = []

    for index in range(len(chunks)):

        ids.append(
            f"paper_{paper_id}_chunk_{index}"
        )

        metadatas.append(
            {
                "paper_id": paper_id,
                "chunk_index": index,
                "pdf_path": pdf_path
            }
        )

    # Remove old embeddings for this paper first.
    #
    # This prevents old chunks from remaining
    # if the user uploads a replacement PDF.
    try:
        collection.delete(
            where={
                "paper_id": paper_id
            }
        )
    except Exception:
        pass

    # Store the new chunks.
    collection.upsert(
        ids=ids,
        documents=chunks,
        embeddings=embeddings,
        metadatas=metadatas
    )

    return {
        "message": "PDF stored in ChromaDB successfully",
        "paper_id": paper_id,
        "chunks": len(chunks)
    }


# --------------------------------
# SEMANTIC SEARCH
# --------------------------------

def semantic_search(
    query: str,
    paper_id: int = None,
    limit: int = 5
):
    """
    Search research-paper chunks using
    semantic similarity.

    If paper_id is provided, only that
    paper will be searched.
    """

    if not query or not query.strip():
        raise ValueError(
            "Search query cannot be empty."
        )

    if limit < 1:
        raise ValueError(
            "Search limit must be at least 1."
        )

    # Lazy-load the embedding model.
    model = get_embedding_model()

    # Convert the user's question/search
    # into an embedding.
    query_embedding = model.encode(
        query,
        show_progress_bar=False
    ).tolist()

    where_filter = None

    # Restrict search to one paper when requested.
    if paper_id is not None:

        where_filter = {
            "paper_id": paper_id
        }

    # Check how many chunks are available.
    if paper_id is not None:

        stored = collection.get(
            where={
                "paper_id": paper_id
            }
        )

        available_chunks = len(
            stored.get("ids", [])
        )

    else:

        available_chunks = collection.count()

    # Nothing has been indexed.
    if available_chunks == 0:

        return []

    # Chroma cannot request more results
    # than are actually stored.
    actual_limit = min(
        limit,
        available_chunks
    )

    # Perform vector similarity search.
    results = collection.query(
        query_embeddings=[
            query_embedding
        ],
        n_results=actual_limit,
        where=where_filter,
        include=[
            "documents",
            "metadatas",
            "distances"
        ]
    )

    matches = []

    documents = results.get(
        "documents",
        [[]]
    )[0]

    metadatas = results.get(
        "metadatas",
        [[]]
    )[0]

    distances = results.get(
        "distances",
        [[]]
    )[0]

    for document, metadata, distance in zip(
        documents,
        metadatas,
        distances
    ):

        matches.append(
            {
                "text": document,
                "metadata": metadata,
                "distance": distance
            }
        )

    return matches


# --------------------------------
# DELETE PAPER FROM CHROMADB
# --------------------------------

def delete_paper_embeddings(
    paper_id: int
):
    """
    Remove all ChromaDB chunks belonging
    to a specific research paper.
    """

    collection.delete(
        where={
            "paper_id": paper_id
        }
    )

    return {
        "message": "Paper removed from ChromaDB",
        "paper_id": paper_id
    }
    # --------------------------------
# GET PAPER CHUNK COUNT
# --------------------------------

def get_paper_chunk_count(paper_id: int):
    """
    Return the number of ChromaDB chunks
    stored for a specific paper.
    """

    results = collection.get(
        where={
            "paper_id": paper_id
        }
    )

    return len(
        results.get("ids", [])
    )


# --------------------------------
# CHECK IF PAPER IS INDEXED
# --------------------------------

def paper_is_indexed(paper_id: int):
    """
    Check whether a paper has embeddings
    stored in ChromaDB.
    """

    return get_paper_chunk_count(paper_id) > 0