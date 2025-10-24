import os
import shutil
import logging
from fastapi import FastAPI, HTTPException, status, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import timedelta
from typing import List

# Import file-file baru kita
from . import models, schemas, crud, auth, database, utils
from .database import engine, SessionLocal, get_db

# Import logic GitOps
from .gitops_logic import GitOpsManager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI()

@app.on_event("startup")
def on_startup():
    # Buat tabel saat aplikasi pertama kali jalan
    models.Base.metadata.create_all(bind=engine)

# --- Konfigurasi CORS ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Inisialisasi GitOps Manager
try:
    gitops = GitOpsManager()
except EnvironmentError as e:
    logger.error(f"FATAL: {e}")
    # Anda bisa exit(1) di sini jika GitOps adalah hard requirement
    # exit(1) 

# --- API Endpoints ---
# Endpoint baru kita ada di bawah prefix /api/v1
api_v1 = FastAPI()

# === Authentication Endpoints ===

@api_v1.post("/token", response_model=schemas.Token)
async def login_for_access_token(db: Session = Depends(get_db), form_data: OAuth2PasswordRequestForm = Depends()):
    user = auth.get_user(db, username=form_data.username)
    if not user or not auth.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=auth.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = auth.create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

@api_v1.post("/users/register", response_model=schemas.User, status_code=status.HTTP_201_CREATED)
def create_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    db_user = crud.get_user_by_username(db, username=user.username)
    if db_user:
        raise HTTPException(status_code=400, detail="Username already registered")
    return crud.create_user(db=db, user=user)

@api_v1.get("/users/me", response_model=schemas.User)
async def read_users_me(current_user: schemas.User = Depends(auth.get_current_user)):
    return current_user

# --- ENDPOINT BARU ---
@api_v1.get("/regions", response_model=List[schemas.Region])
async def get_all_regions(db: Session = Depends(get_db)):
    """Ambil daftar semua region yang tersedia untuk order."""
    return crud.get_regions(db=db)
# ---------------------


# === Service Endpoints ===

@api_v1.get("/services", response_model=List[schemas.Service])
async def get_user_services(
    db: Session = Depends(get_db), 
    current_user: schemas.User = Depends(auth.get_current_user)
):
    """Ambil daftar semua service milik user yang sedang login."""
    return crud.get_services_by_user(db=db, user_id=current_user.id)

@api_v1.post("/services", response_model=schemas.Service, status_code=status.HTTP_202_ACCEPTED)
async def provision_service(
    service: schemas.ServiceCreate, 
    db: Session = Depends(get_db), 
    current_user: schemas.User = Depends(auth.get_current_user)
):
    """Provision service baru (Order)."""
    logger.info(f"User '{current_user.username}' provisioning domain: '{service.domain}' ({service.package})")
    
    db_service = crud.get_service_by_domain(db, domain=service.domain)
    if db_service:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Domain already exists in database")

    # --- PERUBAHAN DI SINI ---
    # 1. Dapatkan info Region (terutama nama branch)
    db_region = crud.get_region_by_id(db, region_id=service.region_id)
    if not db_region:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid region_id")

    try:
        # 2. Lakukan Aksi GitOps, oper 'branch'
        db_username, db_password = gitops.create_service(
            domain=service.domain, 
            package=service.package,
            branch=db_region.branch # <-- OPER BRANCH
        )
    except Exception as e:
        logger.error(f"GitOps create failed: {e}")
        raise HTTPException(status_code=500, detail=f"GitOps operation failed: {e}")

    # 3. Jika GitOps berhasil, simpan ke DB (termasuk password terenkripsi)
    created_service = crud.create_user_service(
        db=db, 
        service=service, 
        user_id=current_user.id,
        db_username=db_username,
        db_password=db_password
    )
    logger.info(f"Service {service.domain} saved to DB for user {current_user.username}")
    
    return created_service

@api_v1.put("/services/{domain}/package", response_model=schemas.Service, status_code=status.HTTP_202_ACCEPTED)
async def update_service_package(
    domain: str, 
    service_update: schemas.ServiceUpdate, 
    db: Session = Depends(get_db), 
    current_user: schemas.User = Depends(auth.get_current_user)
):
    """Update HANYA paket resource (CPU/Memory)."""
    logger.info(f"User '{current_user.username}' updating package for: '{domain}' to '{service_update.package}'")

    db_service = crud.get_service_by_domain_and_owner(db, domain=domain, user_id=current_user.id)
    if not db_service:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Service not found or you are not the owner")

    try:
        # --- PERUBAHAN DI SINI ---
        gitops.update_service_package(
            domain=domain, 
            new_package=service_update.package,
            branch=db_service.region.branch # <-- OPER BRANCH
        )
    except Exception as e:
        logger.error(f"GitOps update package failed: {e}")
        raise HTTPException(status_code=500, detail=f"GitOps operation failed: {e}")

    db_service.package = service_update.package
    db.commit()
    db.refresh(db_service)
    logger.info(f"Service {domain} package updated in DB")

    return db_service


@api_v1.get("/services/{domain}/details", response_model=schemas.ServiceDetails)
async def get_service_details(
    domain: str,
    db: Session = Depends(get_db),
    current_user: schemas.User = Depends(auth.get_current_user)
):
    """Ambil detail service, termasuk password yg di-dekripsi."""
    db_service = crud.get_service_by_domain_and_owner(db, domain=domain, user_id=current_user.id)
    if not db_service:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Service not found or you are not the owner")

    try:
        decrypted_password = utils.decrypt_password(db_service.db_password)
    except Exception as e:
        logger.error(f"Failed to decrypt password for {domain}: {e}")
        # Jangan kirim error detail ke client
        raise HTTPException(status_code=500, detail="Failed to retrieve credentials")

    # --- PERUBAHAN DI SINI ---
    # Kembalikan data dalam skema ServiceDetails
    return schemas.ServiceDetails(
        id=db_service.id,
        domain=db_service.domain,
        package=db_service.package,
        db_username=db_service.db_username,
        db_password=decrypted_password, # Kirim password plain
        region=db_service.region # <-- TAMBAHKAN INI
    )

@api_v1.put("/services/{domain}/domain", response_model=schemas.Service, status_code=status.HTTP_202_ACCEPTED)
async def update_service_domain(
    domain: str,
    domain_update: schemas.ServiceDomainUpdate,
    db: Session = Depends(get_db),
    current_user: schemas.User = Depends(auth.get_current_user)
):
    """Update domain (Operasi Berbahaya - Menghapus & Membuat Ulang PVC)."""
    new_domain = domain_update.new_domain
    logger.warning(f"DESTRUCTIVE op: User '{current_user.username}' changing domain {domain} -> {new_domain}")

    db_service = crud.get_service_by_domain_and_owner(db, domain=domain, user_id=current_user.id)
    if not db_service:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Service not found or you are not the owner")

    # Cek jika domain baru sudah ada
    if crud.get_service_by_domain(db, domain=new_domain):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="New domain name already exists")
    
    try:
        # Kita perlu password lama untuk re-render secret
        password = utils.decrypt_password(db_service.db_password)
        
        # --- PERUBAHAN DI SINI ---
        gitops.update_domain(
            old_domain=domain,
            new_domain=new_domain,
            package=db_service.package,
            db_password=password,
            branch=db_service.region.branch # <-- OPER BRANCH
        )
    except Exception as e:
        logger.error(f"GitOps update domain failed: {e}")
        raise HTTPException(status_code=500, detail=f"GitOps operation failed: {e}")
    
    # Update DB
    updated_service = crud.update_service_domain_db(db, db_service, new_domain)
    logger.info(f"Service domain updated in DB: {domain} -> {new_domain}")

    return updated_service

@api_v1.delete("/services/{domain}", status_code=status.HTTP_202_ACCEPTED)
async def delete_service(
    domain: str,
    db: Session = Depends(get_db),
    current_user: schemas.User = Depends(auth.get_current_user)
):
    """Hapus service (Operasi Berbahaya)."""
    logger.warning(f"DESTRUCTIVE op: User '{current_user.username}' deleting domain {domain}")
    
    db_service = crud.get_service_by_domain_and_owner(db, domain=domain, user_id=current_user.id)
    if not db_service:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Service not found or you are not the owner")
    
    try:
        # --- PERUBAHAN DI SINI ---
        gitops.delete_service(
            domain=domain,
            branch=db_service.region.branch # <-- OPER BRANCH
        )
    except Exception as e:
        logger.error(f"GitOps delete failed: {e}")
        raise HTTPException(status_code=500, detail=f"GitOps operation failed: {e}")

    # Hapus dari DB
    crud.delete_service_db(db, db_service)
    logger.info(f"Service {domain} deleted from DB")
    
    return {"status": "accepted", "message": f"Deletion for {domain} has started."}


# Mount API v1
app.mount("/api/v1", api_v1)

# Endpoint root sederhana
@app.get("/")
def read_root():
    return {"message": "Welcome to the CaaS API"}
