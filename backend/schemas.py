from pydantic import BaseModel
from typing import List, Optional

# --- SKEMA BARU ---
class Region(BaseModel):
    id: int
    name: str
    code: str
    branch: str
    flag_emoji: str
    
    class Config:
        from_attributes = True


# --- Service Schemas ---
class ServiceBase(BaseModel):
    domain: str
    package: str

class ServiceCreate(ServiceBase):
    region_id: int # <-- TAMBAHKAN INI


class Service(ServiceBase):
    id: int
    owner_id: int
    region: Region # <-- TAMBAHKAN INI
    
    class Config:
        from_attributes = True


class ServiceUpdate(BaseModel):
    package: str

# --- User Schemas ---
class UserBase(BaseModel):
    username: str

class UserCreate(BaseModel):
    password: str

class User(UserBase):
    id: int
    services: List[Service] = []
    class Config:
        from_attributes = True # <-- Anda punya 'orm_mode' di file lama, ganti jadi ini

# --- Token Schemas ---
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None

class ServiceDetails(ServiceBase):
    """Skema untuk modal Details, termasuk password."""
    id: int
    db_username: str
    db_password: str # Ini akan berisi password yg sudah di-dekripsi
    region: Region # <-- TAMBAHKAN INI
    
    class Config:
        from_attributes = True

class ServiceDomainUpdate(BaseModel):
    """Skema untuk update domain."""
    new_domain: str
