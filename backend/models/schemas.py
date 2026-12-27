from datetime import datetime

from pydantic import BaseModel

# --- User Schemas ---

class UserCreate(BaseModel):
    email: str
    password: str
    full_name: str | None = None
    first_name: str | None = None
    last_name: str | None = None
    phone: str | None = None

class UserUpdate(BaseModel):
    first_name: str | None = None
    last_name: str | None = None
    phone: str | None = None

class UserResponse(BaseModel):
    id: int
    email: str
    full_name: str
    first_name: str | None = None
    last_name: str | None = None
    phone: str | None = None
    is_pro: bool
    is_admin: bool

    class Config:
        from_attributes = True

class AdminUserUpdate(BaseModel):
    first_name: str | None = None
    last_name: str | None = None
    phone: str | None = None
    is_pro: bool | None = None
    is_admin: bool | None = None

# --- Search & Matching Schemas ---

class SearchCreate(BaseModel):
    start_city: str
    goal_city: str
    path: list[str]
    distance: float
    is_public: bool = False
    comment: str | None = None

class SearchResponse(SearchCreate):
    id: int
    user_id: int
    created_at: datetime

    class Config:
        from_attributes = True

class MatchResponse(BaseModel):
    user_full_name: str
    user_phone: str | None
    start_city: str
    goal_city: str
    path: list[str]
    distance: float
    comment: str | None = None
    created_at: datetime

    class Config:
        from_attributes = True


class PublicSearchResponse(BaseModel):
    id: int
    start_city: str
    goal_city: str
    path: list[str]
    distance: float
    comment: str | None = None
    created_at: datetime

    user_first_name: str | None = None
    user_last_name: str | None = None
    user_phone: str | None = None

    class Config:
        from_attributes = True