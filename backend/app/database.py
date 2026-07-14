import os
from datetime import datetime

from sqlalchemy import (create_engine, Column, Integer, String, Text, DateTime,
                         Float, ForeignKey, JSON)
from sqlalchemy.orm import declarative_base, sessionmaker, relationship

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./hcp_crm.db")

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class HCP(Base):
    __tablename__ = "hcps"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    specialty = Column(String(255), default="")
    hospital = Column(String(255), default="")

    interactions = relationship("Interaction", back_populates="hcp")


class Material(Base):
    __tablename__ = "materials"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    category = Column(String(100), default="brochure")  # brochure, sample, leave-behind


class Interaction(Base):
    __tablename__ = "interactions"

    id = Column(Integer, primary_key=True, index=True)
    hcp_id = Column(Integer, ForeignKey("hcps.id"), nullable=True)
    hcp_name = Column(String(255), nullable=False)
    interaction_type = Column(String(50), default="Meeting")  # Meeting, Call, Email, Conference
    date = Column(String(20))
    time = Column(String(20))
    attendees = Column(Text, default="")
    topics_discussed = Column(Text, default="")
    materials_shared = Column(JSON, default=list)
    samples_distributed = Column(JSON, default=list)
    sentiment = Column(String(20), default="Neutral")  # Positive, Neutral, Negative
    outcomes = Column(Text, default="")
    follow_up_actions = Column(Text, default="")
    ai_suggested_followups = Column(JSON, default=list)
    source = Column(String(20), default="form")  # "form" or "chat"
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    hcp = relationship("HCP", back_populates="interactions")


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(100), index=True)
    role = Column(String(20))  # user, assistant, tool
    content = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)


def init_db():
    Base.metadata.create_all(bind=engine)
    # seed a few materials for the search_materials tool demo
    db = SessionLocal()
    try:
        if db.query(Material).count() == 0:
            db.add_all([
                Material(name="OncoBoost Phase III PDF", category="brochure"),
                Material(name="CardioSafe Efficacy Deck", category="brochure"),
                Material(name="OncoBoost 10mg Sample Pack", category="sample"),
                Material(name="CardioSafe Starter Kit", category="sample"),
            ])
            db.commit()
    finally:
        db.close()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
