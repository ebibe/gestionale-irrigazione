from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# Database SQLite locale
DATABASE_URL = "sqlite:///./gestionale_irrigazione.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    """Restituisce una sessione del database"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    """Inizializza il database ricreando tutte le tabelle (drop + create)"""
    from entity.models import Cliente, Operaio, Materiale, Progetto, ProgettoGiornaliero, LavoroOperaio, MaterialeUtilizzato, Bolla, Buono
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

def safe_init_db():
    """Inizializza il database creando le tabelle se mancano (senza drop)."""
    from entity.models import Cliente, Operaio, Materiale, Progetto, ProgettoGiornaliero, LavoroOperaio, MaterialeUtilizzato, Bolla, Buono
    Base.metadata.create_all(bind=engine)
