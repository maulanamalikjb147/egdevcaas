from sqlalchemy.orm import Session
from . import models, schemas
from .auth import get_password_hash
from .utils import encrypt_password

def get_user_by_username(db: Session, username: str):
    return db.query(models.User).filter(models.User.username == username).first()

def create_user(db: Session, user: schemas.UserCreate):
    hashed_password = get_password_hash(user.password)
    db_user = models.User(username=user.username, hashed_password=hashed_password)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

def get_services_by_user(db: Session, user_id: int):
    return db.query(models.Service).filter(models.Service.owner_id == user_id).all()

def get_service_by_domain(db: Session, domain: str):
    return db.query(models.Service).filter(models.Service.domain == domain).first()

#def create_user_service(db: Session, service: schemas.ServiceCreate, user_id: int):
#    db_service = models.Service(**service.dict(), owner_id=user_id)
#    db.add(db_service)
#    db.commit()
#    db.refresh(db_service)
#    return db_service
def create_user_service(db: Session, service: schemas.ServiceCreate, user_id: int, db_username: str, db_password: str):
    """Simpan service DAN password terenkripsi."""
    encrypted_pass = encrypt_password(db_password)
    db_service = models.Service(
        **service.dict(), 
        owner_id=user_id,
        db_username=db_username,
        db_password=encrypted_pass
    )
    db.add(db_service)
    db.commit()
    db.refresh(db_service)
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
