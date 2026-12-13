from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from ..database import get_db
from ..models.user import User, UserPreferences
from ..schemas.auth import UserRegister, UserLogin, TokenResponse, UserProfile, UserPreferencesSchema
from ..utils.auth_utils import hash_password, verify_password, create_token, get_current_user

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

@router.post("/register", response_model=TokenResponse)
def register(req: UserRegister, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == req.email.lower().strip()).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email address already exists."
        )
    user = User(
        name=req.name.strip(),
        email=req.email.lower().strip(),
        hashed_password=hash_password(req.password)
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    # Initialize user preferences
    prefs = UserPreferences(user_id=user.id)
    db.add(prefs)
    db.commit()

    token = create_token(user.id)
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        user_id=user.id,
        name=user.name,
        email=user.email
    )

@router.post("/login", response_model=TokenResponse)
def login(req: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == req.email.lower().strip()).first()
    if not user or not verify_password(req.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password."
        )
    token = create_token(user.id)
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        user_id=user.id,
        name=user.name,
        email=user.email
    )

@router.post("/logout")
def logout(user: User = Depends(get_current_user)):
    return {"status": "ok", "message": "Successfully logged out."}

@router.get("/profile", response_model=UserProfile)
def get_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    prefs = db.query(UserPreferences).filter(UserPreferences.user_id == user.id).first()
    pref_schema = None
    if prefs:
        pref_schema = UserPreferencesSchema(
            preferred_styles=prefs.preferred_styles,
            favorite_occasions=prefs.favorite_occasions,
            favorite_colors=prefs.favorite_colors,
            budget_limit=prefs.budget_limit
        )
    return UserProfile(
        id=user.id,
        name=user.name,
        email=user.email,
        created_at=user.created_at,
        preferences=pref_schema
    )

@router.put("/preferences", response_model=UserPreferencesSchema)
def update_preferences(
    prefs_in: UserPreferencesSchema,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    prefs = db.query(UserPreferences).filter(UserPreferences.user_id == user.id).first()
    if not prefs:
        prefs = UserPreferences(user_id=user.id)
        db.add(prefs)
    
    prefs.preferred_styles = prefs_in.preferred_styles
    prefs.favorite_occasions = prefs_in.favorite_occasions
    prefs.favorite_colors = prefs_in.favorite_colors
    prefs.budget_limit = prefs_in.budget_limit
    
    db.commit()
    db.refresh(prefs)
    return UserPreferencesSchema(
        preferred_styles=prefs.preferred_styles,
        favorite_occasions=prefs.favorite_occasions,
        favorite_colors=prefs.favorite_colors,
        budget_limit=prefs.budget_limit
    )
