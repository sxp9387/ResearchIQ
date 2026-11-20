import chromadb

from pypdf import PdfReader
from sentence_transformers import SentenceTransformer



CHROMA_PATH = "./chroma_db"

client = chromadb.PersistentClient(
    path=CHROMA_PATH
)

collection = client.get_or_create_collection(
    name="research_papers"
)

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

def store_pdf(
    pdf_path: str,
    paper_id: int
):
    """
    Extract text from an uploaded PDF,
    split it into chunks, generate embeddings,
    and store everything in ChromaDB.
    """

    reader = PdfReader(pdf_path)
    chunks = []
    chunk_pages = []
    for page_number, page in enumerate(reader.pages, start=1):
        page_text = page.extract_text() or ""

        # Remove unnecessary PDF line breaks and extra spaces.
        page_text = " ".join(page_text.split())

        for chunk in chunk_text(page_text):
            chunks.append(chunk)
            chunk_pages.append(page_number)

    if not chunks:
        raise ValueError("No readable text was found in the PDF.")

    model = get_embedding_model()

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
                "page_number": chunk_pages[index],
                "pdf_path": pdf_path
            }
        )

    try:
        collection.delete(
            where={
                "paper_id": paper_id
            }
        )
    except Exception:
        pass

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


def _is_broad_paper_question(query: str) -> bool:
    """Recognize questions best answered by a paper's opening sections."""
    question = query.casefold()
    return any(phrase in question for phrase in (
        "main contribution", "key contribution", "contributions of",
        "main idea", "main topic", "about this paper", "about the paper",
        "purpose of", "research problem", "main finding", "main result",
        "summarize", "summary", "overview", "what does this paper",
        "concept of", "concept behind", "main concept",
        "what is this paper about", "what is the paper about",
        "explain the paper", "explain this paper",
        "central idea", "key idea", "research objective",
    ))


def _looks_like_references(text: str) -> bool:
    """Heuristic only; do not treat reference-like text as primary evidence."""
    import re
    sample = text[:650].casefold()
    if re.search(r"(^|\n)\s*(references|bibliography)\s*(\n|$)", sample):
        return True
    citations = len(re.findall(r"\[\d{1,3}\]", text))
    return citations >= 4 and any(term in sample for term in (
        "proceedings of", "arxiv preprint", "conference on", "journal of"
    ))


def semantic_search(query: str, paper_id: int = None, limit: int = 5):
    """Find relevant chunks, including the abstract for broad paper questions.

    Keeps the original return structure used by main.py:
    [{"text": ..., "metadata": ..., "distance": ...}, ...].
    """
    if not query or not query.strip():
        raise ValueError("Search query cannot be empty.")
    if limit < 1:
        raise ValueError("Search limit must be at least 1.")

    where_filter = {"paper_id": paper_id} if paper_id is not None else None
    if paper_id is not None:
        stored = collection.get(where=where_filter, include=["documents", "metadatas"])
        available_chunks = len(stored.get("ids", []))
    else:
        stored = None
        available_chunks = collection.count()
    if not available_chunks:
        return []

    model = get_embedding_model()
    embedding = model.encode(query, show_progress_bar=False).tolist()
    broad = paper_id is not None and _is_broad_paper_question(query)
    candidate_limit = min(available_chunks, max(limit * 6, 25) if broad else limit)
    results = collection.query(
        query_embeddings=[embedding],
        n_results=candidate_limit,
        where=where_filter,
        include=["documents", "metadatas", "distances"],
    )
    candidates = [
        {"text": doc, "metadata": meta or {}, "distance": dist}
        for doc, meta, dist in zip(
            results.get("documents", [[]])[0],
            results.get("metadatas", [[]])[0],
            results.get("distances", [[]])[0],
        )
    ]
    if not broad:
        return candidates[:limit]

    opening = []
    for doc, meta in zip(stored.get("documents", []), stored.get("metadatas", [])):
        meta = meta or {}
        page = meta.get("page_number")
        if isinstance(page, int) and page <= 2 and doc and not _looks_like_references(doc):
            opening.append({"text": doc, "metadata": meta, "distance": None})
    opening.sort(key=lambda item: (
        item["metadata"].get("page_number", 999),
        item["metadata"].get("chunk_index", 999999),
    ))

    chosen = []
    seen = set()
    def add(item):
        meta = item["metadata"]
        key = (meta.get("paper_id"), meta.get("chunk_index"))
        if key not in seen and len(chosen) < limit:
            seen.add(key)
            chosen.append(item)

    # Prioritize opening chunks that mention the abstract or introduction.
    def opening_priority(item):
        text = item["text"].casefold()
        if "abstract" in text:
            return 0
        if "introduction" in text:
            return 1
        return 2

    opening.sort(key=opening_priority)

    # Reserve up to two slots for the most useful opening sections.
    for item in opening[:min(2, limit)]:
        add(item)
    for item in candidates:
        if not _looks_like_references(item["text"]):
            add(item)
    # Fallback if the PDF has no other available content.
    for item in candidates:
        add(item)
    return chosen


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

def paper_is_indexed(paper_id: int):
    """
    Check whether a paper has embeddings
    stored in ChromaDB.
    """

    return get_paper_chunk_count(paper_id) > 0
