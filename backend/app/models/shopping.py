from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from ..database import Base

class PurchaseCandidate(Base):
    __tablename__ = 'purchase_candidates'

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    name = Column(String(128), default='Shopping Candidate')
    image_path = Column(String(255), nullable=True)
    category = Column(String(64), nullable=False)
    dominant_color = Column(String(32), nullable=False)
    price = Column(Float, nullable=False, default=0.0)
    expected_wears = Column(Integer, nullable=False, default=20)
    decision = Column(String(16), nullable=False)  # BUY, MAYBE, SKIP
    reason = Column(Text, default='')
    cost_per_wear = Column(Float, default=0.0)
    new_outfit_estimate = Column(Integer, default=0)
    similar_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="purchase_candidates")
