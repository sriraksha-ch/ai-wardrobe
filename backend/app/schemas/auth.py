from pydantic import BaseModel, ConfigDict, EmailStr
from typing import Optional, List
from datetime import datetime

class UserRegister(BaseModel):
    name: str
    email: str
    password: str

class UserLogin(BaseModel):
    email: str
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: int
    name: str
    email: str

class UserPreferencesSchema(BaseModel):
    preferred_styles: str = "casual,smart casual"
    favorite_occasions: str = "college,casual outing,work"
    favorite_colors: str = "black,white,blue"
    budget_limit: float = 5000.0

class UserProfile(BaseModel):
    id: int
    name: str
    email: str
    created_at: datetime
    preferences: Optional[UserPreferencesSchema] = None

    model_config = ConfigDict(from_attributes=True)
