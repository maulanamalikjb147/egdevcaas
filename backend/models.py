from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship
from .database import Base

# --- MODEL BARU ---
class Region(Base):
    __tablename__ = "regions"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    code = Column(String, unique=True)
    branch = Column(String)
    flag_emoji = Column(String)
    
    services = relationship("Service", back_populates="region")


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    services = relationship("Service", back_populates="owner")


class Service(Base):
    __tablename__ = "services"
    id = Column(Integer, primary_key=True, index=True)
    domain = Column(String, unique=True, index=True)
    package = Column(String)
    db_username = Column(String, default="root")
    db_password = Column(String)
    
    owner_id = Column(Integer, ForeignKey("users.id"))
    owner = relationship("User", back_populates="services")
    
    # --- TAMBAHAN RELASI REGION ---
    region_id = Column(Integer, ForeignKey("regions.id"))
    region = relationship("Region", back_populates="services")
