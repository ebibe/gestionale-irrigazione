"""
Service per la gestione degli Operai
Implementa CRUD con validazione case-insensitive e controllo duplicati
"""
from sqlalchemy.orm import Session
from sqlalchemy import func
from entity.models import Operaio
from typing import List, Optional


class DuplicateWarning(Exception):
    """Eccezione sollevata quando si trova un possibile duplicato"""
    def __init__(self, message: str, existing_items: List):
        self.message = message
        self.existing_items = existing_items
        super().__init__(self.message)


class OperaioService:

    @staticmethod
    def normalizza_testo(testo: str) -> str:
        """Converte il testo in maiuscolo per standardizzazione"""
        return testo.strip().upper() if testo else ""

    @staticmethod
    def cerca_duplicati(db: Session, nome: str, cognome: str, exclude_id: Optional[int] = None) -> List[Operaio]:
        """Cerca operai con stesso nome e cognome (case-insensitive)"""
        query = db.query(Operaio).filter(
            func.upper(Operaio.nome) == OperaioService.normalizza_testo(nome),
            func.upper(Operaio.cognome) == OperaioService.normalizza_testo(cognome)
        )
        if exclude_id:
            query = query.filter(Operaio.id != exclude_id)
        return query.all()

    @staticmethod
    def crea_operaio(db: Session, nome: str, cognome: str, telefono: str = None,
                     note: str = None, force: bool = False) -> Operaio:
        """
        Crea un nuovo operaio
        Args:
            force: Se True, ignora l'avviso di duplicato e crea comunque
        Raises:
            DuplicateWarning: Se esiste già un operaio con stesso nome/cognome e force=False
        """
        if not nome or not cognome:
            raise ValueError("Nome e cognome sono obbligatori")

        # Controlla duplicati
        if not force:
            duplicati = OperaioService.cerca_duplicati(db, nome, cognome)
            if duplicati:
                raise DuplicateWarning(
                    f"Esiste già un operaio con nome '{nome}' e cognome '{cognome}'. Vuoi crearlo comunque?",
                    duplicati
                )

        # Normalizza nome e cognome in maiuscolo
        operaio = Operaio(
            nome=OperaioService.normalizza_testo(nome),
            cognome=OperaioService.normalizza_testo(cognome),
            telefono=telefono,
            note=note
        )
        db.add(operaio)
        db.commit()
        db.refresh(operaio)
        return operaio

    @staticmethod
    def aggiorna_operaio(db: Session, operaio_id: int, nome: str = None, cognome: str = None,
                        telefono: str = None, note: str = None, force: bool = False) -> Operaio:
        """
        Aggiorna un operaio esistente
        Args:
            force: Se True, ignora l'avviso di duplicato e aggiorna comunque
        """
        operaio = db.query(Operaio).filter(Operaio.id == operaio_id).first()
        if not operaio:
            raise ValueError(f"Operaio con ID {operaio_id} non trovato")

        # Se cambiano nome o cognome, controlla duplicati
        if (nome or cognome) and not force:
            nuovo_nome = nome if nome else operaio.nome
            nuovo_cognome = cognome if cognome else operaio.cognome
            duplicati = OperaioService.cerca_duplicati(db, nuovo_nome, nuovo_cognome, exclude_id=operaio_id)
            if duplicati:
                raise DuplicateWarning(
                    f"Esiste già un operaio con nome '{nuovo_nome}' e cognome '{nuovo_cognome}'. Vuoi aggiornarlo comunque?",
                    duplicati
                )

        if nome is not None:
            operaio.nome = OperaioService.normalizza_testo(nome)
        if cognome is not None:
            operaio.cognome = OperaioService.normalizza_testo(cognome)
        if telefono is not None:
            operaio.telefono = telefono
        if note is not None:
            operaio.note = note

        db.commit()
        db.refresh(operaio)
        return operaio

    @staticmethod
    def elimina_operaio(db: Session, operaio_id: int) -> bool:
        """Elimina un operaio"""
        operaio = db.query(Operaio).filter(Operaio.id == operaio_id).first()
        if not operaio:
            raise ValueError(f"Operaio con ID {operaio_id} non trovato")

        db.delete(operaio)
        db.commit()
        return True

    @staticmethod
    def get_operaio(db: Session, operaio_id: int) -> Optional[Operaio]:
        """Recupera un operaio per ID"""
        return db.query(Operaio).filter(Operaio.id == operaio_id).first()

    @staticmethod
    def get_tutti_operai(db: Session) -> List[Operaio]:
        """Recupera tutti gli operai"""
        return db.query(Operaio).all()

    @staticmethod
    def cerca_operai(db: Session, query: str) -> List[Operaio]:
        """
        Cerca operai per nome, cognome o telefono (case-insensitive)
        """
        search_term = f"%{query.upper()}%"
        return db.query(Operaio).filter(
            (func.upper(Operaio.nome).like(search_term)) |
            (func.upper(Operaio.cognome).like(search_term)) |
            (func.upper(Operaio.telefono).like(search_term))
        ).all()

