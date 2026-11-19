"""ResearchIQ authenticated tag endpoints. Include using build_tag_router(get_current_user)."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import func
import models
from database import get_db

class TagCreate(BaseModel):
    name: str = Field(min_length=1, max_length=60)

class TagResponse(BaseModel):
    id: int
    name: str
    model_config = {"from_attributes": True}

def build_tag_router(get_current_user):
    router = APIRouter(prefix="/tags", tags=["Tags"])

    def owned_paper(paper_id, db, user):
        paper = db.query(models.Paper).filter(
            models.Paper.id == paper_id,
            models.Paper.user_id == user.id
        ).first()
        if not paper:
            raise HTTPException(status_code=404, detail="Paper not found")
        return paper

    def owned_tag(tag_id, db, user):
        tag = db.query(models.Tag).filter(
            models.Tag.id == tag_id,
            models.Tag.user_id == user.id
        ).first()
        if not tag:
            raise HTTPException(status_code=404, detail="Tag not found")
        return tag

    @router.get("", response_model=list[TagResponse])
    def list_tags(db: Session = Depends(get_db), user=Depends(get_current_user)):
        return db.query(models.Tag).filter(models.Tag.user_id == user.id).order_by(models.Tag.name).all()

    @router.post("", response_model=TagResponse, status_code=201)
    def create_tag(payload: TagCreate, db: Session = Depends(get_db), user=Depends(get_current_user)):
        name = payload.name.strip()
        if not name:
            raise HTTPException(status_code=422, detail="Tag name cannot be empty")
        existing = db.query(models.Tag).filter(
            models.Tag.user_id == user.id,
            func.lower(models.Tag.name) == name.lower()
        ).first()
        if existing:
            raise HTTPException(status_code=409, detail="Tag already exists")
        tag = models.Tag(name=name, user_id=user.id)
        db.add(tag)
        db.commit()
        db.refresh(tag)
        return tag

    @router.get("/papers/{paper_id}", response_model=list[TagResponse])
    def paper_tags(paper_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
        owned_paper(paper_id, db, user)
        return db.query(models.Tag).join(models.PaperTag, models.PaperTag.tag_id == models.Tag.id).filter(
            models.PaperTag.paper_id == paper_id,
            models.Tag.user_id == user.id
        ).order_by(models.Tag.name).all()

    @router.post("/papers/{paper_id}/{tag_id}", response_model=list[TagResponse])
    def add_paper_tag(paper_id: int, tag_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
        owned_paper(paper_id, db, user)
        owned_tag(tag_id, db, user)
        link = db.query(models.PaperTag).filter(
            models.PaperTag.paper_id == paper_id, models.PaperTag.tag_id == tag_id
        ).first()
        if not link:
            db.add(models.PaperTag(paper_id=paper_id, tag_id=tag_id))
            db.commit()
        return paper_tags(paper_id, db, user)

    @router.delete("/papers/{paper_id}/{tag_id}", response_model=list[TagResponse])
    def remove_paper_tag(paper_id: int, tag_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
        owned_paper(paper_id, db, user)
        owned_tag(tag_id, db, user)
        db.query(models.PaperTag).filter(
            models.PaperTag.paper_id == paper_id, models.PaperTag.tag_id == tag_id
        ).delete(synchronize_session=False)
        db.commit()
        return paper_tags(paper_id, db, user)

    @router.delete("/{tag_id}", status_code=204)
    def delete_tag(tag_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
        tag = owned_tag(tag_id, db, user)
        db.query(models.PaperTag).filter(models.PaperTag.tag_id == tag.id).delete(synchronize_session=False)
        db.delete(tag)
        db.commit()

    return router
