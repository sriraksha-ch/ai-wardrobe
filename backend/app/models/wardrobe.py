from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from ..database import Base

class WardrobeItem(Base):
    __tablename__ = 'wardrobe_items'

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    
    category = Column(String(64), nullable=False, index=True)
    subcategory = Column(String(64), default='')
    dominant_color = Column(String(32), nullable=False, index=True)
    dominant_hex = Column(String(16), default='#000000')
    secondary_colors = Column(String(255), default='[]')  # JSON array
    pattern = Column(String(64), default='solid')
    material = Column(String(64), default='cotton')
    style = Column(String(64), default='casual')
    occasion = Column(String(64), default='casual outing')
    season = Column(String(64), default='all-season')
    brand = Column(String(64), default='')
    purchase_price = Column(Float, default=0.0)
    purchase_date = Column(String(32), default='')
    wear_count = Column(Integer, default=0)
    favorite = Column(Boolean, default=False)
    image_path = Column(String(255), nullable=True)
    embedding = Column(Text, nullable=True)  # JSON-encoded 128 float array
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="wardrobe_items")
    outfit_items = relationship("OutfitItem", back_populates="wardrobe_item", cascade="all, delete-orphan")
