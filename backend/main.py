import shutil

from fastapi.responses import FileResponse
from pathlib import Path

from fastapi import (
    FastAPI,
    Depends,
    HTTPException,
    UploadFile,
    File,
    Form,
    status
)

from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials
)

from sqlalchemy.orm import Session
from pydantic import BaseModel

from datetime import datetime, timedelta, timezone

from passlib.context import CryptContext
from jose import JWTError, jwt

import os
import shutil

import chroma_service
import models
import schemas

from database import engine, get_db
from ai_services import search_papers as search_research_papers


# ============================================================
# DATABASE SETUP
# ============================================================

models.Base.metadata.create_all(
    bind=engine
)


# ============================================================
# FASTAPI APP
# ============================================================

app = FastAPI(
    title="ResearchIQ API",
    description=(
        "Backend API for the ResearchIQ "
        "AI-powered research assistant"
    ),
    version="1.0.0"
)


# ============================================================
# CORS
# ============================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:5174",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# AUTHENTICATION SETUP
# ============================================================

SECRET_KEY = os.getenv(
    "JWT_SECRET_KEY",
    "researchiq-development-secret-key"
)

ALGORITHM = "HS256"

# Login lasts for 24 hours.
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24


password_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto"
)


security = HTTPBearer()


# ============================================================
# PASSWORD HELPERS
# ============================================================

def hash_password(
    password: str
):
    """
    Hash a password before saving it
    to the database.
    """

    return password_context.hash(
        password
    )


def verify_password(
    plain_password: str,
    hashed_password: str
):
    """
    Compare a login password with the
    password hash stored in the database.
    """

    return password_context.verify(
        plain_password,
        hashed_password
    )


# ============================================================
# JWT TOKEN
# ============================================================

def create_access_token(
    user_id: int
):
    """
    Create a JWT access token for a user.
    """

    expiration = (
        datetime.now(timezone.utc)
        + timedelta(
            minutes=ACCESS_TOKEN_EXPIRE_MINUTES
        )
    )

    payload = {
        "sub": str(user_id),
        "exp": expiration
    }

    return jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )


# ============================================================
# GET CURRENT USER
# ============================================================

def get_current_user(
    credentials: HTTPAuthorizationCredentials
    = Depends(security),
    db: Session = Depends(get_db)
):
    """
    Validate a JWT token and return the
    currently logged-in user.
    """

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=(
            "Invalid or expired "
            "authentication token"
        )
    )

    try:

        token = credentials.credentials

        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        user_id = payload.get(
            "sub"
        )

        if user_id is None:
            raise credentials_exception

        user_id = int(
            user_id
        )

    except (
        JWTError,
        ValueError
    ):
        raise credentials_exception

    user = db.query(
        models.User
    ).filter(
        models.User.id == user_id
    ).first()

    if user is None:
        raise credentials_exception

    return user
from researchiq_tag_routes import build_tag_router

app.include_router(build_tag_router(get_current_user))


# ============================================================
# ROOT / HEALTH
# ============================================================

@app.get("/")
def root():

    return {
        "message": (
            "ResearchIQ Backend is running!"
        ),
        "status": "success"
    }


@app.get("/health")
def health_check():

    return {
        "status": "healthy"
    }


# ============================================================
# USER REGISTRATION
# ============================================================

@app.post(
    "/auth/register",
    response_model=schemas.TokenResponse
)
def register_user(
    user: schemas.UserRegister,
    db: Session = Depends(get_db)
):
    """
    Register a new ResearchIQ account.
    """

    name = user.name.strip()
    email = user.email.strip().lower()

    if not name:

        raise HTTPException(
            status_code=400,
            detail="Name cannot be empty"
        )

    if len(user.password) < 6:

        raise HTTPException(
            status_code=400,
            detail=(
                "Password must be at least "
                "6 characters long"
            )
        )

    existing_user = db.query(
        models.User
    ).filter(
        models.User.email == email
    ).first()

    if existing_user:

        raise HTTPException(
            status_code=400,
            detail=(
                "An account with this "
                "email already exists"
            )
        )

    new_user = models.User(
        name=name,
        email=email,
        hashed_password=hash_password(
            user.password
        )
    )

    db.add(
        new_user
    )

    db.commit()

    db.refresh(
        new_user
    )

    access_token = create_access_token(
        new_user.id
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": new_user
    }


# ============================================================
# USER LOGIN
# ============================================================

@app.post(
    "/auth/login",
    response_model=schemas.TokenResponse
)
def login_user(
    user: schemas.UserLogin,
    db: Session = Depends(get_db)
):
    """
    Log an existing ResearchIQ user in.
    """

    email = user.email.strip().lower()

    existing_user = db.query(
        models.User
    ).filter(
        models.User.email == email
    ).first()

    if existing_user is None:

        raise HTTPException(
            status_code=401,
            detail=(
                "Incorrect email or password"
            )
        )

    password_correct = verify_password(
        user.password,
        existing_user.hashed_password
    )

    if not password_correct:

        raise HTTPException(
            status_code=401,
            detail=(
                "Incorrect email or password"
            )
        )

    access_token = create_access_token(
        existing_user.id
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": existing_user
    }


# ============================================================
# CURRENT USER
# ============================================================

@app.get(
    "/auth/me",
    response_model=schemas.UserResponse
)
def get_logged_in_user(
    current_user: models.User
    = Depends(get_current_user)
):
    """
    Return information about the
    currently authenticated user.
    """

    return current_user


# ============================================================
# COLLECTION MANAGEMENT
# ============================================================

def _owned_collection(collection_id: int, db: Session, user_id: int):
    collection = db.query(models.Collection).filter(
        models.Collection.id == collection_id,
        models.Collection.user_id == user_id
    ).first()
    if collection is None:
        raise HTTPException(status_code=404, detail="Collection not found")
    return collection


def _owned_paper(paper_id: int, db: Session, user_id: int):
    paper = db.query(models.Paper).filter(
        models.Paper.id == paper_id,
        models.Paper.user_id == user_id
    ).first()
    if paper is None:
        raise HTTPException(status_code=404, detail="Paper not found")
    return paper


@app.post("/collections", response_model=schemas.CollectionResponse)
def create_collection(
    collection: schemas.CollectionCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    new_collection = models.Collection(
        name=collection.name,
        description=collection.description,
        user_id=current_user.id
    )
    db.add(new_collection)
    db.commit()
    db.refresh(new_collection)
    return new_collection


@app.get("/collections", response_model=list[schemas.CollectionResponse])
def get_collections(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    return db.query(models.Collection).filter(
        models.Collection.user_id == current_user.id
    ).all()


@app.get("/collections/{collection_id}", response_model=schemas.CollectionResponse)
def get_collection(
    collection_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    return _owned_collection(collection_id, db, current_user.id)


@app.delete("/collections/{collection_id}")
def delete_collection(
    collection_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    collection = _owned_collection(collection_id, db, current_user.id)
    db.delete(collection)
    db.commit()
    return {"message": "Collection deleted successfully"}


# ============================================================
# PAPER MANAGEMENT
# ============================================================

@app.post("/papers", response_model=schemas.PaperResponse)
def create_paper(
    paper: schemas.PaperCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    # PDF paths must be established by the authenticated upload route.
    new_paper = models.Paper(
        title=paper.title,
        authors=paper.authors,
        abstract=paper.abstract,
        year=paper.year,
        source=paper.source,
        url=paper.url,
        pdf_path=None,
        user_id=current_user.id
    )
    db.add(new_paper)
    db.commit()
    db.refresh(new_paper)
    return new_paper


@app.get("/papers", response_model=list[schemas.PaperResponse])
def get_papers(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    return db.query(models.Paper).filter(
        models.Paper.user_id == current_user.id
    ).all()


@app.get("/papers/{paper_id}", response_model=schemas.PaperResponse)
def get_paper(
    paper_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    return _owned_paper(paper_id, db, current_user.id)


class PaperFlagsUpdate(BaseModel):
    is_starred: bool | None = None
    is_pinned: bool | None = None


@app.patch("/papers/{paper_id}/flags", response_model=schemas.PaperResponse)
def update_paper_flags(
    paper_id: int,
    changes: PaperFlagsUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    paper = _owned_paper(paper_id, db, current_user.id)
    if changes.is_starred is None and changes.is_pinned is None:
        raise HTTPException(status_code=422, detail="Specify a flag to update")
    if changes.is_starred is not None:
        paper.is_starred = changes.is_starred
    if changes.is_pinned is not None:
        paper.is_pinned = changes.is_pinned
    db.commit()
    db.refresh(paper)
    return paper


@app.delete("/papers/{paper_id}")
def delete_paper(
    paper_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    paper = _owned_paper(paper_id, db, current_user.id)
    try:
        chroma_service.delete_paper_embeddings(paper_id)
    except Exception as e:
        print(f"Warning: Could not remove ChromaDB embeddings for paper {paper_id}: {e}")
    db.delete(paper)
    db.commit()
    return {"message": "Paper deleted successfully"}


# ============================================================
# COLLECTION PAPERS
# ============================================================

@app.post("/collections/{collection_id}/papers")
def add_paper_to_collection(
    collection_id: int,
    request: schemas.AddPaperToCollection,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    _owned_collection(collection_id, db, current_user.id)
    _owned_paper(request.paper_id, db, current_user.id)
    existing = db.query(models.CollectionPaper).filter(
        models.CollectionPaper.collection_id == collection_id,
        models.CollectionPaper.paper_id == request.paper_id
    ).first()
    if existing is not None:
        return {"message": "Paper already in collection"}
    link = models.CollectionPaper(
        collection_id=collection_id,
        paper_id=request.paper_id
    )
    db.add(link)
    db.commit()
    return {"message": "Paper added to collection successfully"}


@app.get("/collections/{collection_id}/papers", response_model=list[schemas.PaperResponse])
def get_collection_papers(
    collection_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    _owned_collection(collection_id, db, current_user.id)
    return db.query(models.Paper).join(
        models.CollectionPaper,
        models.CollectionPaper.paper_id == models.Paper.id
    ).filter(
        models.CollectionPaper.collection_id == collection_id,
        models.Paper.user_id == current_user.id
    ).all()


@app.delete("/collections/{collection_id}/papers/{paper_id}")
def remove_paper_from_collection(
    collection_id: int,
    paper_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    _owned_collection(collection_id, db, current_user.id)
    _owned_paper(paper_id, db, current_user.id)
    link = db.query(models.CollectionPaper).filter(
        models.CollectionPaper.collection_id == collection_id,
        models.CollectionPaper.paper_id == paper_id
    ).first()
    if link is None:
        raise HTTPException(status_code=404, detail="Paper is not in this collection")
    db.delete(link)
    db.commit()
    return {"message": "Paper removed from collection successfully"}


# ============================================================
# AUTOMATIC OPEN-ACCESS PDF IMPORT
# ============================================================

@app.post("/papers/{paper_id}/import-open-access")
def import_open_access_paper(
    paper_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    import open_access_service

    paper = _owned_paper(paper_id, db, current_user.id)
    if paper.pdf_path and chroma_service.paper_is_indexed(paper_id):
        return {
            "status": "already_indexed",
            "paper_id": paper_id,
            "message": "This paper is already ready for AI analysis"
        }

    temp_path = None
    destination = None
    try:
        temp_path, source_url = open_access_service.download_open_access_pdf(paper.url)
        # Keep files unique to this paper; do not overwrite the user's uploaded PDF.
        os.makedirs("uploads", exist_ok=True)
        destination = os.path.join("uploads", f"open_access_paper_{paper_id}.pdf")
        # Validate and index before recording the PDF path in SQLite.
        result = chroma_service.store_pdf(temp_path, paper_id)
        shutil.move(temp_path, destination)
        temp_path = None
        paper.pdf_path = destination
        db.commit()
        return {
            "status": "ready",
            "paper_id": paper_id,
            "chunks_stored": result["chunks"],
            "source_url": source_url,
            "message": "Open-access PDF downloaded and indexed successfully"
        }
    except open_access_service.NoOpenAccessPDF as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        db.rollback()
        raise HTTPException(
            status_code=502,
            detail=f"Could not import and process the open-access PDF: {exc}"
        )
    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)


# ============================================================
# RESEARCH PAPER SEARCH
# ============================================================

@app.get(
    "/search"
)
def search_papers(
    q: str
):

    if not q.strip():

        raise HTTPException(
            status_code=400,
            detail=(
                "Search query cannot be empty"
            )
        )

    try:

        from research_search_service import search_researchiq
        results = search_researchiq(q, search_research_papers, limit=10)

        return {
            "query": q,
            "count": len(results),
            "results": results
        }

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=(
                f"Search failed: {str(e)}"
            )
        )


# ============================================================
# PDF UPLOAD
# ============================================================

UPLOAD_DIR = "uploads"

os.makedirs(
    UPLOAD_DIR,
    exist_ok=True
)


@app.post(
    "/upload"
)
def upload_pdf(
    paper_id: int = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):

    # Only the paper owner may upload or overwrite its PDF.
    paper = _owned_paper(paper_id, db, current_user.id)

    # Validate filename.
    if not file.filename:

        raise HTTPException(
            status_code=400,
            detail="No file was selected"
        )

    # Only PDF files are allowed.
    if not file.filename.lower().endswith(
        ".pdf"
    ):

        raise HTTPException(
            status_code=400,
            detail=(
                "Only PDF files are allowed"
            )
        )

    safe_original_name = os.path.basename(
        file.filename
    )

    filename = (
        f"paper_{paper_id}_"
        f"{safe_original_name}"
    )

    file_path = os.path.join(
        UPLOAD_DIR,
        filename
    )

    try:

        # Save the PDF.
        with open(
            file_path,
            "wb"
        ) as buffer:

            shutil.copyfileobj(
                file.file,
                buffer
            )

        # Process PDF and store embeddings.
        chroma_result = (
            chroma_service.store_pdf(
                pdf_path=file_path,
                paper_id=paper_id
            )
        )

        # Save PDF path after successful
        # Chroma processing.
        paper.pdf_path = file_path

        db.commit()

        db.refresh(
            paper
        )

        return {
            "message": (
                "PDF uploaded and processed "
                "successfully"
            ),
            "paper_id": paper_id,
            "filename": filename,
            "pdf_path": file_path,
            "chunks_stored": (
                chroma_result["chunks"]
            )
        }

    except Exception as e:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail=(
                "PDF processing failed: "
                f"{str(e)}"
            )
        )


# ============================================================
# SEMANTIC SEARCH
# ============================================================

@app.get(
    "/semantic-search"
)
def semantic_search_paper(
    q: str,
    paper_id: int,
    limit: int = 5,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Search inside an uploaded research paper
    using SentenceTransformer embeddings
    and ChromaDB.
    """

    if not q.strip():

        raise HTTPException(
            status_code=400,
            detail=(
                "Search query cannot be empty"
            )
        )

    if limit < 1 or limit > 10:

        raise HTTPException(
            status_code=400,
            detail=(
                "Limit must be between "
                "1 and 10"
            )
        )

    paper = _owned_paper(paper_id, db, current_user.id)

    if not paper.pdf_path:

        raise HTTPException(
            status_code=400,
            detail=(
                "This paper does not have "
                "an uploaded PDF. Upload a PDF "
                "before using semantic search."
            )
        )

    try:

        matches = (
            chroma_service.semantic_search(
                query=q,
                paper_id=paper_id,
                limit=limit
            )
        )

        return {
            "query": q,
            "paper_id": paper.id,
            "paper_title": paper.title,
            "count": len(matches),
            "results": matches
        }

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=(
                "Semantic search failed: "
                f"{str(e)}"
            )
        )


# ============================================================
# AI RESEARCH ASSISTANT REQUEST MODELS
# ============================================================

class AIQuestionRequest(
    BaseModel
):
    paper_id: int
    question: str


class AISummaryRequest(
    BaseModel
):
    paper_id: int


class AICompareRequest(
    BaseModel
):
    paper_a_id: int
    paper_b_id: int


# ============================================================
# AI HELPER - LOAD FUNCTION
# ============================================================

def _get_ai_function(
    function_name: str
):
    """
    Load an AI service function only when
    its endpoint is used.
    """

    import ai_services

    function = getattr(
        ai_services,
        function_name,
        None
    )

    if function is None:

        raise HTTPException(
            status_code=503,
            detail=(
                f"AI service '{function_name}' "
                "is not configured yet."
            )
        )

    return function


# ============================================================
# AI HELPER - REQUIRE UPLOADED PAPER
# ============================================================

def _require_uploaded_paper(
    paper_id: int,
    db: Session,
    user_id: int
):
    """
    Make sure a paper exists and has
    an uploaded PDF.
    """

    paper = _owned_paper(paper_id, db, user_id)

    if not paper.pdf_path:

        raise HTTPException(
            status_code=400,
            detail=(
                f"'{paper.title}' does not "
                "have an uploaded PDF"
            )
        )

    return paper


# ============================================================
# AI HELPER - SOURCES TO CONTEXT
# ============================================================

def _sources_to_context(
    sources
):
    """
    Convert ChromaDB search results into
    context text that OpenAI can use.
    """

    context_parts = []

    for index, source in enumerate(
        sources,
        start=1
    ):

        text = source.get(
            "text",
            ""
        ).strip()

        if text:

            context_parts.append(
                f"Section {index}:\n{text}"
            )

    return "\n\n".join(
        context_parts
    )


# ============================================================
# AI Q&A
# ============================================================

@app.post(
    "/ai/ask"
)
def ask_paper_question(
    request: AIQuestionRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Answer a question using relevant sections
    retrieved from the selected research paper.
    """

    question = request.question.strip()

    if not question:

        raise HTTPException(
            status_code=400,
            detail=(
                "Question cannot be empty"
            )
        )

    paper = _require_uploaded_paper(
        request.paper_id,
        db,
        current_user.id
    )

    try:

        # Retrieve relevant PDF sections.
        sources = (
            chroma_service.semantic_search(
                query=question,
                paper_id=paper.id,
                limit=5
            )
        )

        if not sources:

            raise HTTPException(
                status_code=404,
                detail=(
                    "No relevant PDF sections "
                    "were found for this question"
                )
            )

        context = _sources_to_context(
            sources
        )

        # Include verified paper metadata alongside retrieved PDF text.
        paper_metadata = (
            f"Paper title: {paper.title or 'Unknown'}\n"
            f"Authors: {paper.authors or 'Unknown'}\n"
            f"Publication year: {paper.year or 'Unknown'}\n"
            f"Paper URL: {paper.url or 'Not available'}\n"
        )

        context = (
            "PAPER METADATA:\n"
            f"{paper_metadata}\n"
            "RETRIEVED PDF SECTIONS:\n"
            f"{context}\n\n"
            "Use paper metadata for questions about the "
            "title, authors, and publication year. "
            "For citations, use only verified metadata "
            "and do not invent missing details. "
            "Use retrieved PDF sections for questions "
            "about the paper's content."
        )

        if not context:

            raise HTTPException(
                status_code=404,
                detail=(
                    "No readable PDF context "
                    "was found"
                )
            )

        answer_research_question = (
            _get_ai_function(
                "answer_research_question"
            )
        )

        answer = answer_research_question(
            question=question,
            context=context,
            paper_title=paper.title
        )

        return {
            "paper_id": paper.id,
            "paper_title": paper.title,
            "question": question,
            "answer": answer,
            "sources": sources
        }

    except HTTPException:
        raise

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=(
                "AI question failed: "
                f"{str(e)}"
            )
        )


# ============================================================
# AI PAPER SUMMARIZATION
# ============================================================

@app.post(
    "/ai/summarize"
)
def summarize_paper(
    request: AISummaryRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Generate an AI summary using sections
    retrieved from the uploaded PDF.
    """

    paper = _require_uploaded_paper(
        request.paper_id,
        db,
        current_user.id
    )

    try:

        sources = (
            chroma_service.semantic_search(
                query=(
                    "main topic purpose methods "
                    "results findings conclusion"
                ),
                paper_id=paper.id,
                limit=10
            )
        )

        if not sources:

            raise HTTPException(
                status_code=404,
                detail=(
                    "No indexed PDF sections "
                    "were found for this paper"
                )
            )

        context = _sources_to_context(
            sources
        )

        if not context:

            raise HTTPException(
                status_code=404,
                detail=(
                    "No readable PDF content "
                    "was found"
                )
            )

        summarize_research_paper = (
            _get_ai_function(
                "summarize_research_paper"
            )
        )

        summary = summarize_research_paper(
            context=context,
            paper_title=paper.title
        )

        return {
            "paper_id": paper.id,
            "paper_title": paper.title,
            "summary": summary
        }

    except HTTPException:
        raise

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=(
                "Paper summarization failed: "
                f"{str(e)}"
            )
        )


# ============================================================
# AI PAPER COMPARISON
# ============================================================

@app.post(
    "/ai/compare"
)
def compare_papers_endpoint(
    request: AICompareRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """
    Compare two uploaded research papers
    using their indexed PDF content.
    """

    if (
        request.paper_a_id
        == request.paper_b_id
    ):

        raise HTTPException(
            status_code=400,
            detail=(
                "Choose two different papers"
            )
        )

    paper_a = _require_uploaded_paper(
        request.paper_a_id,
        db,
        current_user.id
    )

    paper_b = _require_uploaded_paper(
        request.paper_b_id,
        db,
        current_user.id
    )

    try:

        # Retrieve broad content from paper A.
        sources_a = (
            chroma_service.semantic_search(
                query=(
                    "main topic purpose methods "
                    "results findings conclusion"
                ),
                paper_id=paper_a.id,
                limit=10
            )
        )

        # Retrieve broad content from paper B.
        sources_b = (
            chroma_service.semantic_search(
                query=(
                    "main topic purpose methods "
                    "results findings conclusion"
                ),
                paper_id=paper_b.id,
                limit=10
            )
        )

        if not sources_a:

            raise HTTPException(
                status_code=404,
                detail=(
                    "No indexed PDF sections "
                    f"found for '{paper_a.title}'"
                )
            )

        if not sources_b:

            raise HTTPException(
                status_code=404,
                detail=(
                    "No indexed PDF sections "
                    f"found for '{paper_b.title}'"
                )
            )

        context_a = _sources_to_context(
            sources_a
        )

        context_b = _sources_to_context(
            sources_b
        )

        if not context_a:

            raise HTTPException(
                status_code=404,
                detail=(
                    "No readable content found "
                    f"for '{paper_a.title}'"
                )
            )

        if not context_b:

            raise HTTPException(
                status_code=404,
                detail=(
                    "No readable content found "
                    f"for '{paper_b.title}'"
                )
            )

        compare_research_papers = (
            _get_ai_function(
                "compare_research_papers"
            )
        )

        comparison = (
            compare_research_papers(
                paper1_context=context_a,
                paper2_context=context_b,
                paper1_title=paper_a.title,
                paper2_title=paper_b.title
            )
        )

        return {
            "paper_a": {
                "id": paper_a.id,
                "title": paper_a.title
            },
            "paper_b": {
                "id": paper_b.id,
                "title": paper_b.title
            },
            "comparison": comparison
        }

    except HTTPException:
        raise

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=(
                "Paper comparison failed: "
                f"{str(e)}"
            )
        )
@app.get("/papers/{paper_id}/pdf")
def view_paper_pdf(
    paper_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    paper = _require_uploaded_paper(
        paper_id,
        db,
        current_user.id
    )

    pdf_path = Path(paper.pdf_path)

    if not pdf_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="PDF file not found"
        )

    return FileResponse(
        path=str(pdf_path),
        media_type="application/pdf",
        content_disposition_type="inline",
        filename=f"paper_{paper.id}.pdf"
    )