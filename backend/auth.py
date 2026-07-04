from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
import secrets
from typing import Optional

# In-memory token store: clears on server restart (acceptable for demo)
# Maps token (str) -> dict of identity info
TOKEN_STORE: dict[str, dict] = {}

DEMO_CREDENTIALS = {
    "ramen_das":    {"role": "farmer",   "plot_id": "plot_001", "display_name": "Ramen Das",    "password": "verifasal2026"},
    "subal_mondal": {"role": "farmer",   "plot_id": "plot_002", "display_name": "Subal Mondal", "password": "verifasal2026"},
    "anita_biswas": {"role": "farmer",   "plot_id": "plot_003", "display_name": "Anita Biswas", "password": "verifasal2026"},
    "reviewer":     {"role": "reviewer", "plot_id": None,       "display_name": "Claims Reviewer", "password": "verifasal2026"},
}

router = APIRouter()

class LoginRequest(BaseModel):
    username: str
    password: str

class LoginResponse(BaseModel):
    token: str
    role: str
    plot_id: Optional[str]
    display_name: str

@router.post("/login", response_model=LoginResponse)
def login(req: LoginRequest):
    user_info = DEMO_CREDENTIALS.get(req.username)
    if not user_info or user_info["password"] != req.password:
        raise HTTPException(status_code=401, detail="Invalid username or password")
    
    token = secrets.token_urlsafe(32)
    identity = {
        "username": req.username,
        "role": user_info["role"],
        "plot_id": user_info["plot_id"],
        "display_name": user_info["display_name"],
    }
    TOKEN_STORE[token] = identity
    
    return LoginResponse(
        token=token,
        role=identity["role"],
        plot_id=identity["plot_id"],
        display_name=identity["display_name"],
    )

from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

security = HTTPBearer()

def get_current_identity(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    identity = TOKEN_STORE.get(token)
    if not identity:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return identity

def require_auth(required_role: str = None):
    def role_checker(identity: dict = Depends(get_current_identity)):
        if required_role and identity.get("role") != required_role:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return identity
    return role_checker

@router.get("/me")
def get_me(identity: dict = Depends(get_current_identity)):
    return {
        "role": identity["role"],
        "plot_id": identity["plot_id"],
        "display_name": identity["display_name"],
        "username": identity["username"],
    }

def require_farmer_owns_plot(requested_plot_id: str, identity: dict):
    if identity.get("role") == "farmer" and identity.get("plot_id") != requested_plot_id:
        raise HTTPException(status_code=403, detail="You can only submit claims for your own plot.")
