from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    ForeignKey
)
from sqlalchemy.orm import relationship
from datetime import datetime

from database import Base


# ============================================================
# USER
# ============================================================

class User(Base):
    __tablename__ = "users"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    name = Column(
        String,
        nullable=False
    )

    email = Column(
        String,
        unique=True,
        index=True,
        nullable=False
    )

    hashed_password = Column(
        String,
        nullable=False
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )


# ============================================================
# PAPER
# ============================================================

class Paper(Base):
    __tablename__ = "papers"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    title = Column(
        String,
        nullable=False
    )

    authors = Column(
        String,
        nullable=True
    )

    abstract = Column(
        Text,
        nullable=True
    )

    year = Column(
        Integer,
        nullable=True
    )

    source = Column(
        String,
        nullable=True
    )

    url = Column(
        String,
        nullable=True
    )

    pdf_path = Column(
        String,
        nullable=True
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )

    collections = relationship(
        "CollectionPaper",
        back_populates="paper",
        cascade="all, delete-orphan"
    )


# ============================================================
# COLLECTION
# ============================================================

class Collection(Base):
    __tablename__ = "collections"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    name = Column(
        String,
        nullable=False
    )

    description = Column(
        Text,
        nullable=True
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )

    papers = relationship(
        "CollectionPaper",
        back_populates="collection",
        cascade="all, delete-orphan"
    )


# ============================================================
# COLLECTION <-> PAPER RELATIONSHIP
# ============================================================

class CollectionPaper(Base):
    __tablename__ = "collection_papers"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    collection_id = Column(
        Integer,
        ForeignKey("collections.id"),
        nullable=False
    )

    paper_id = Column(
        Integer,
        ForeignKey("papers.id"),
        nullable=False
    )

    collection = relationship(
        "Collection",
        back_populates="papers"
    )

    paper = relationship(
        "Paper",
        back_populates="collections"
    )