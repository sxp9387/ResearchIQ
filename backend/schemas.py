from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime


# ============================================================
# USER SCHEMAS
# ============================================================

class UserRegister(BaseModel):
    name: str
    email: EmailStr
    password: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    created_at: datetime

    model_config = {
        "from_attributes": True
    }


# ============================================================
# TOKEN SCHEMA
# ============================================================

class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse


# ============================================================
# PAPER SCHEMAS
# ============================================================

class PaperCreate(BaseModel):
    title: str
    authors: Optional[str] = None
    abstract: Optional[str] = None
    year: Optional[int] = None
    source: Optional[str] = None
    url: Optional[str] = None
    pdf_path: Optional[str] = None


class PaperResponse(PaperCreate):
    is_starred: bool = False
    is_pinned: bool = False
    id: int
    created_at: datetime

    model_config = {
        "from_attributes": True
    }


# ============================================================
# COLLECTION SCHEMAS
# ============================================================

class CollectionCreate(BaseModel):
    name: str
    description: Optional[str] = None


class CollectionResponse(CollectionCreate):
    id: int
    created_at: datetime

    model_config = {
        "from_attributes": True
    }


# ============================================================
# ADD PAPER TO COLLECTION
# ============================================================

class AddPaperToCollection(BaseModel):
    paper_id: int