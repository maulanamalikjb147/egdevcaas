# backend/crud.py

from sqlalchemy.orm import Session, joinedload
from . import models, schemas
from .auth import get_password_hash
from .utils import encrypt_password # Pastikan Anda punya file utils.py

def get_user_by_username(db: Session, username: str):
    return db.query(models.User).filter(models.User.username == username).first()

def create_user(db: Session, user: schemas.UserCreate):
    hashed_password = get_password_hash(user.password)
    db_user = models.User(username=user.username, hashed_password=hashed_password)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

# --- FUNGSI BARU ---
def get_regions(db: Session):
    """Ambil semua region yang tersedia."""
    return db.query(models.Region).all()

def get_region_by_id(db: Session, region_id: int):
    """Ambil satu region berdasarkan ID."""
    return db.query(models.Region).filter(models.Region.id == region_id).first()
# --------------------


def get_services_by_user(db: Session, user_id: int):
    # Modifikasi: Tambahkan joinedload(models.Service.region)
    return db.query(models.Service).options(
        joinedload(models.Service.region)
    ).filter(models.Service.owner_id == user_id).all()

def get_service_by_domain(db: Session, domain: str):
    # Modifikasi: Tambahkan joinedload(models.Service.region)
    return db.query(models.Service).options(
        joinedload(models.Service.region)
    ).filter(models.Service.domain == domain).first()

def get_service_by_domain_and_owner(db: Session, domain: str, user_id: int):
    """Helper baru untuk cek kepemilikan."""
    # Modifikasi: Tambahkan joinedload(models.Service.region)
    return db.query(models.Service).options(
        joinedload(models.Service.region)
    ).filter(
        models.Service.domain == domain,
        models.Service.owner_id == user_id
    ).first()

def create_user_service(db: Session, service: schemas.ServiceCreate, user_id: int, db_username: str, db_password: str):
    """Simpan service DAN password terenkripsi."""
    encrypted_pass = encrypt_password(db_password)
    # Modifikasi: Tambah 'region_id'
    db_service = models.Service(
        domain=service.domain,
        package=service.package,
        region_id=service.region_id, # <-- TAMBAHKAN INI
        owner_id=user_id,
        db_username=db_username,
        db_password=encrypted_pass
    )
    db.add(db_service)
    db.commit()
    db.refresh(db_service)
    
    # Refresh lagi agar relasi 'region' ter-load
    db.refresh(db_service, attribute_names=['region'])
    return db_service

def update_service_domain_db(db: Session, db_service: models.Service, new_domain: str):
    """Update domain di DB."""
    db_service.domain = new_domain
    db.commit()
    db.refresh(db_service)
    return db_service

def delete_service_db(db: Session, db_service: models.Service):
    """Hapus service dari DB."""
    db.delete(db_service)
    db.commit()
