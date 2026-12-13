import base64, hashlib, hmac, json, time
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from .config import settings
from .db import get_db
from .models import User

def hash_password(password: str) -> str:
    salt = hashlib.sha256(str(time.time_ns()).encode()).hexdigest()[:24]
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 120000).hex()
    return f"pbkdf2$120000${salt}${digest}"

def verify_password(password: str, stored: str) -> bool:
    try:
        _, rounds, salt, digest = stored.split("$")
        actual=hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), int(rounds)).hex()
        return hmac.compare_digest(actual,digest)
    except Exception: return False

def _b64(v:bytes)->str: return base64.urlsafe_b64encode(v).decode().rstrip("=")
def _unb64(v:str)->bytes: return base64.urlsafe_b64decode(v+"="*(-len(v)%4))
def create_token(uid:int)->str:
    header=_b64(json.dumps({"alg":"HS256","typ":"JWT"},separators=(",",":")).encode())
    payload=_b64(json.dumps({"sub":str(uid),"exp":int(time.time())+86400},separators=(",",":")).encode())
    sig=_b64(hmac.new(settings.jwt_secret.encode(),f"{header}.{payload}".encode(),hashlib.sha256).digest())
    return f"{header}.{payload}.{sig}"

def decode_token(token:str)->int:
    h,p,s=token.split("."); expected=_b64(hmac.new(settings.jwt_secret.encode(),f"{h}.{p}".encode(),hashlib.sha256).digest())
    if not hmac.compare_digest(s,expected): raise ValueError
    data=json.loads(_unb64(p));
    if int(data["exp"])<int(time.time()): raise ValueError
    return int(data["sub"])

bearer=HTTPBearer()
def current_user(creds:HTTPAuthorizationCredentials=Depends(bearer),db:Session=Depends(get_db)):
    try: uid=decode_token(creds.credentials)
    except Exception: raise HTTPException(401,"Invalid or expired token")
    user=db.get(User,uid)
    if not user: raise HTTPException(401,"User not found")
    return user
