from datetime import datetime
from sqlalchemy import String, Integer, Float, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .db import Base

class User(Base):
    __tablename__='users'
    id: Mapped[int]=mapped_column(primary_key=True)
    email: Mapped[str]=mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str]=mapped_column(String(255))
    name: Mapped[str]=mapped_column(String(120), default='')
    created_at: Mapped[datetime]=mapped_column(DateTime, default=datetime.utcnow)
    preferences: Mapped['UserPreference|None']=relationship(back_populates='user', uselist=False, cascade='all,delete-orphan')
    wardrobe: Mapped[list['WardrobeItem']]=relationship(back_populates='user', cascade='all,delete-orphan')

class UserPreference(Base):
    __tablename__='user_preferences'
    id: Mapped[int]=mapped_column(primary_key=True)
    user_id: Mapped[int]=mapped_column(ForeignKey('users.id'), unique=True)
    preferred_colors: Mapped[str]=mapped_column(Text, default='')
    style: Mapped[str]=mapped_column(String(80), default='casual')
    default_occasion: Mapped[str]=mapped_column(String(80), default='college')
    user: Mapped[User]=relationship(back_populates='preferences')

class WardrobeItem(Base):
    __tablename__='wardrobe_items'
    id: Mapped[int]=mapped_column(primary_key=True)
    user_id: Mapped[int]=mapped_column(ForeignKey('users.id'), index=True)
    image_path: Mapped[str|None]=mapped_column(String(500))
    category: Mapped[str]=mapped_column(String(80), default='tops')
    subcategory: Mapped[str]=mapped_column(String(80), default='')
    dominant_color: Mapped[str]=mapped_column(String(80), default='unknown')
    secondary_colors: Mapped[str]=mapped_column(Text, default='')
    pattern: Mapped[str]=mapped_column(String(80), default='solid')
    material: Mapped[str]=mapped_column(String(80), default='unknown')
    style: Mapped[str]=mapped_column(String(80), default='casual')
    occasion: Mapped[str]=mapped_column(String(80), default='casual')
    season: Mapped[str]=mapped_column(String(80), default='all')
    brand: Mapped[str]=mapped_column(String(120), default='')
    purchase_price: Mapped[float]=mapped_column(Float, default=0)
    purchase_date: Mapped[str]=mapped_column(String(30), default='')
    wear_count: Mapped[int]=mapped_column(Integer, default=0)
    favorite: Mapped[bool]=mapped_column(Boolean, default=False)
    embedding: Mapped[str|None]=mapped_column(Text)
    created_at: Mapped[datetime]=mapped_column(DateTime, default=datetime.utcnow)
    user: Mapped[User]=relationship(back_populates='wardrobe')

class Outfit(Base):
    __tablename__='outfits'
    id: Mapped[int]=mapped_column(primary_key=True)
    user_id: Mapped[int]=mapped_column(ForeignKey('users.id'))
    occasion: Mapped[str]=mapped_column(String(80), default='casual')
    season: Mapped[str]=mapped_column(String(80), default='all')
    style: Mapped[str]=mapped_column(String(80), default='casual')
    score: Mapped[float]=mapped_column(Float, default=0)
    explanation: Mapped[str]=mapped_column(Text, default='')
    favorite: Mapped[bool]=mapped_column(Boolean, default=False)
    created_at: Mapped[datetime]=mapped_column(DateTime, default=datetime.utcnow)

class OutfitItem(Base):
    __tablename__='outfit_items'
    id: Mapped[int]=mapped_column(primary_key=True)
    outfit_id: Mapped[int]=mapped_column(ForeignKey('outfits.id', ondelete='CASCADE'))
    wardrobe_item_id: Mapped[int]=mapped_column(ForeignKey('wardrobe_items.id'))

class PurchaseCandidate(Base):
    __tablename__='purchase_candidates'
    id: Mapped[int]=mapped_column(primary_key=True)
    user_id: Mapped[int]=mapped_column(ForeignKey('users.id'))
    image_path: Mapped[str|None]=mapped_column(String(500))
    category: Mapped[str]=mapped_column(String(80), default='tops')
    dominant_color: Mapped[str]=mapped_column(String(80), default='unknown')
    price: Mapped[float]=mapped_column(Float, default=0)
    expected_wears: Mapped[int]=mapped_column(Integer, default=10)
    decision: Mapped[str]=mapped_column(String(20), default='MAYBE')
    analysis: Mapped[str]=mapped_column(Text, default='')
    created_at: Mapped[datetime]=mapped_column(DateTime, default=datetime.utcnow)
