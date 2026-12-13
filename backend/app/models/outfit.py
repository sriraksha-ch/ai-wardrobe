from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from ..database import Base

class Outfit(Base):
    __tablename__ = 'outfits'

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    name = Column(String(128), default='Curated Outfit')
    occasion = Column(String(64), default='casual outing')
    season = Column(String(64), default='all-season')
    style = Column(String(64), default='casual')
    compatibility_score = Column(Float, default=75.0)
    attention_score = Column(Float, default=70.0)
    explanation = Column(Text, default='[]')  # JSON array of reasons
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="outfits")
    items = relationship("OutfitItem", back_populates="outfit", cascade="all, delete-orphan")
    favorites = relationship("FavoriteOutfit", back_populates="outfit", cascade="all, delete-orphan")


class OutfitItem(Base):
    __tablename__ = 'outfit_items'

    id = Column(Integer, primary_key=True, index=True)
    outfit_id = Column(Integer, ForeignKey('outfits.id', ondelete='CASCADE'), nullable=False, index=True)
    wardrobe_item_id = Column(Integer, ForeignKey('wardrobe_items.id', ondelete='CASCADE'), nullable=False, index=True)

    outfit = relationship("Outfit", back_populates="items")
    wardrobe_item = relationship("WardrobeItem", back_populates="outfit_items")


class FavoriteOutfit(Base):
    __tablename__ = 'favorite_outfits'

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    outfit_id = Column(Integer, ForeignKey('outfits.id', ondelete='CASCADE'), nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="favorite_outfits")
    outfit = relationship("Outfit", back_populates="favorites")
