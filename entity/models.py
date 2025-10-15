from sqlalchemy import Column, Integer, String, Float, Date, ForeignKey
from sqlalchemy.orm import relationship
from entity.database import Base

# ===================== CLIENTE =====================
class Cliente(Base):
    __tablename__ = "clienti"
    id = Column(Integer, primary_key=True)
    nome = Column(String, nullable=False)
    cognome = Column(String, nullable=False)
    telefono = Column(String)
    descrizione = Column(String)
    progetti = relationship("Progetto", back_populates="cliente")

# ===================== PROGETTO =====================
class Progetto(Base):
    __tablename__ = "progetti"
    id = Column(Integer, primary_key=True)
    nome = Column(String, nullable=False)  # non unique globale, duplicati gestiti via service
    via = Column(String)
    codice = Column(String(2))  # Codice stato fatturazione: DF (Da Fatturare), FA (Fatturato)
    codice_univoco = Column(String)  # Codice univoco generato automaticamente: INIZIALI_NOMEPROGETTO_DATA
    cliente_id = Column(Integer, ForeignKey("clienti.id"))
    cliente = relationship("Cliente", back_populates="progetti", lazy="joined")
    giornate = relationship("ProgettoGiornaliero", back_populates="progetto", cascade="all, delete-orphan")
    materiali_usati = relationship("MaterialeUtilizzato", back_populates="progetto", cascade="all, delete-orphan")
    # Campi attivi
    descrizione = Column(String)
    stato = Column(String, nullable=False, default='in_corso')  # valori: in_corso, completato, sospeso, annullato
    data_inizio = Column(Date)  # Data inizio progetto
    data_fine = Column(Date)  # Data fine progetto

    def calcola_prezzo_finale(self):
        return sum(mu.get_prezzo_totale() for mu in self.materiali_usati)

# ===================== OPERAIO =====================
class Operaio(Base):
    __tablename__ = "operai"
    id = Column(Integer, primary_key=True)
    nome = Column(String, nullable=False)
    cognome = Column(String, nullable=False)
    telefono = Column(String)
    note = Column(String)
    lavori = relationship("LavoroOperaio", back_populates="operaio")

# ===================== PROGETTO GIORNALIERO =====================
class ProgettoGiornaliero(Base):
    __tablename__ = "progetti_giornalieri"
    id = Column(Integer, primary_key=True)
    data = Column(Date, nullable=False)
    descrizione = Column(String)  # Descrizione della giornata lavorativa
    progetto_id = Column(Integer, ForeignKey("progetti.id"), nullable=False)
    progetto = relationship("Progetto", back_populates="giornate")
    lavori = relationship("LavoroOperaio", back_populates="giornata", cascade="all, delete-orphan")
    materiali_usati = relationship("MaterialeUtilizzato", back_populates="giornata", cascade="all, delete-orphan")
    bolle = relationship("Bolla", back_populates="giornata", cascade="all, delete-orphan")
    buoni = relationship("Buono", back_populates="giornata", cascade="all, delete-orphan")

    def get_tot_ore(self):
        """Calcola il totale delle ore lavorate da tutti gli operai in questa giornata"""
        return sum(l.ore_lavorate for l in self.lavori)

    def get_num_operai(self):
        """Restituisce il numero di operai unici che hanno lavorato in questa giornata"""
        # Conta operai unici, anche se lo stesso operaio ha più slot
        return len({l.operaio_id for l in self.lavori if l.operaio_id is not None})

# ===================== MATERIALE =====================
class Materiale(Base):
    __tablename__ = "materiali"
    id = Column(Integer, primary_key=True)
    nome = Column(String, nullable=False, unique=True)
    # Campi aggiuntivi richiesti dalla UI
    descrizione = Column(String)
    prezzo_unitario = Column(Float, nullable=False, default=0.0)

# ===================== MATERIALE UTILIZZATO =====================
class MaterialeUtilizzato(Base):
    __tablename__ = "materiali_usati"
    id = Column(Integer, primary_key=True)
    quantita = Column(Integer, nullable=False)
    materiale_id = Column(Integer, ForeignKey("materiali.id"))
    materiale = relationship("Materiale")
    progetto_id = Column(Integer, ForeignKey("progetti.id"))
    progetto = relationship("Progetto", back_populates="materiali_usati")
    giornata_id = Column(Integer, ForeignKey("progetti_giornalieri.id"))
    giornata = relationship("ProgettoGiornaliero", back_populates="materiali_usati")

    def get_prezzo_totale(self):
        return self.materiale.prezzo_unitario * self.quantita

# ===================== LAVORO OPERAIO =====================
class LavoroOperaio(Base):
    __tablename__ = "lavori_operai"
    id = Column(Integer, primary_key=True)
    ore_lavorate = Column(Float, nullable=False)
    mezzo = Column(String)
    # Nuovi campi orari e descrizione per supportare la UI Giornaliero
    ora_inizio = Column(String)  # formato "hh:mm"
    ora_fine = Column(String)    # formato "hh:mm"
    descrizione = Column(String)
    operaio_id = Column(Integer, ForeignKey("operai.id"))
    operaio = relationship("Operaio", back_populates="lavori")
    giornata_id = Column(Integer, ForeignKey("progetti_giornalieri.id"))
    giornata = relationship("ProgettoGiornaliero", back_populates="lavori")
    data = Column(Date)

# ===================== BOLLE e BUONI =====================
# Bolle e Buoni sono documenti (immagini o PDF) associati a una giornata lavorativa
# Il campo 'path' contiene il percorso del file salvato
class Bolla(Base):
    __tablename__ = "bolle"
    id = Column(Integer, primary_key=True)
    path = Column(String, nullable=False)  # Path del file (es: "uploads/bolle/bolla_123.pdf")
    giornata_id = Column(Integer, ForeignKey("progetti_giornalieri.id"), nullable=False)
    giornata = relationship("ProgettoGiornaliero", back_populates="bolle")

class Buono(Base):
    __tablename__ = "buoni"
    id = Column(Integer, primary_key=True)
    path = Column(String, nullable=False)  # Path del file (es: "uploads/buoni/buono_456.jpg")
    giornata_id = Column(Integer, ForeignKey("progetti_giornalieri.id"), nullable=False)
    giornata = relationship("ProgettoGiornaliero", back_populates="buoni")
