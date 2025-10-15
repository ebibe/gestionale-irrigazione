"""
Service per la gestione dei Clienti
Implementa CRUD con validazione case-insensitive e controllo duplicati
"""
from sqlalchemy.orm import Session
from sqlalchemy import func
from entity.models import Cliente
from typing import List, Optional


class DuplicateWarning(Exception):
    """Eccezione sollevata quando si trova un possibile duplicato"""
    def __init__(self, message: str, existing_items: List):
        self.message = message
        self.existing_items = existing_items
        super().__init__(self.message)


class ClienteService:

    @staticmethod
    def normalizza_testo(testo: str) -> str:
        """Converte il testo in maiuscolo per standardizzazione"""
        return testo.strip().upper() if testo else ""

    @staticmethod
    def cerca_duplicati(db: Session, nome: str, cognome: str, exclude_id: Optional[int] = None) -> List[Cliente]:
        """Cerca clienti con stesso nome e cognome (case-insensitive)"""
        query = db.query(Cliente).filter(
            func.upper(Cliente.nome) == ClienteService.normalizza_testo(nome),
            func.upper(Cliente.cognome) == ClienteService.normalizza_testo(cognome)
        )
        if exclude_id:
            query = query.filter(Cliente.id != exclude_id)
        return query.all()

    @staticmethod
    def crea_cliente(db: Session, nome: str, cognome: str, telefono: str = None,
                     descrizione: str = None, force: bool = False) -> Cliente:
        """
        Crea un nuovo cliente
        Args:
            force: Se True, ignora l'avviso di duplicato e crea comunque
        Raises:
            DuplicateWarning: Se esiste già un cliente con stesso nome/cognome e force=False
        """
        if not nome or not cognome:
            raise ValueError("Nome e cognome sono obbligatori")

        # Controlla duplicati
        if not force:
            duplicati = ClienteService.cerca_duplicati(db, nome, cognome)
            if duplicati:
                raise DuplicateWarning(
                    f"Esiste già un cliente con nome '{nome}' e cognome '{cognome}'. Vuoi crearlo comunque?",
                    duplicati
                )

        # Normalizza nome e cognome in maiuscolo
        cliente = Cliente(
            nome=ClienteService.normalizza_testo(nome),
            cognome=ClienteService.normalizza_testo(cognome),
            telefono=telefono,
            descrizione=descrizione
        )
        db.add(cliente)
        db.commit()
        db.refresh(cliente)
        return cliente

    @staticmethod
    def aggiorna_cliente(db: Session, cliente_id: int, nome: str = None, cognome: str = None,
                        telefono: str = None, descrizione: str = None, force: bool = False) -> Cliente:
        """
        Aggiorna un cliente esistente
        Args:
            force: Se True, ignora l'avviso di duplicato e aggiorna comunque
        """
        cliente = db.query(Cliente).filter(Cliente.id == cliente_id).first()
        if not cliente:
            raise ValueError(f"Cliente con ID {cliente_id} non trovato")

        # Se cambiano nome o cognome, controlla duplicati
        if (nome or cognome) and not force:
            nuovo_nome = nome if nome else cliente.nome
            nuovo_cognome = cognome if cognome else cliente.cognome
            duplicati = ClienteService.cerca_duplicati(db, nuovo_nome, nuovo_cognome, exclude_id=cliente_id)
            if duplicati:
                raise DuplicateWarning(
                    f"Esiste già un cliente con nome '{nuovo_nome}' e cognome '{nuovo_cognome}'. Vuoi aggiornarlo comunque?",
                    duplicati
                )

        if nome is not None:
            cliente.nome = ClienteService.normalizza_testo(nome)
        if cognome is not None:
            cliente.cognome = ClienteService.normalizza_testo(cognome)
        if telefono is not None:
            cliente.telefono = telefono
        if descrizione is not None:
            cliente.descrizione = descrizione

        db.commit()
        db.refresh(cliente)
        return cliente

    @staticmethod
    def elimina_cliente(db: Session, cliente_id: int) -> bool:
        """Elimina un cliente"""
        cliente = db.query(Cliente).filter(Cliente.id == cliente_id).first()
        if not cliente:
            raise ValueError(f"Cliente con ID {cliente_id} non trovato")

        db.delete(cliente)
        db.commit()
        return True

    @staticmethod
    def get_cliente(db: Session, cliente_id: int) -> Optional[Cliente]:
        """Recupera un cliente per ID"""
        return db.query(Cliente).filter(Cliente.id == cliente_id).first()

    @staticmethod
    def get_tutti_clienti(db: Session) -> List[Cliente]:
        """Recupera tutti i clienti"""
        return db.query(Cliente).all()

    @staticmethod
    def cerca_clienti(db: Session, query: str) -> List[Cliente]:
        """
        Cerca clienti per nome, cognome o telefono (case-insensitive)
        """
        search_term = f"%{query.upper()}%"
        return db.query(Cliente).filter(
            (func.upper(Cliente.nome).like(search_term)) |
            (func.upper(Cliente.cognome).like(search_term)) |
            (func.upper(Cliente.telefono).like(search_term))
        ).all()

