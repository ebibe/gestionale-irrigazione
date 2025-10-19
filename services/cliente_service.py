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

    def __init__(self, db: Session):
        self.db = db

    def normalizza_testo(self, testo: str) -> str:
        """Converte il testo in maiuscolo per standardizzazione"""
        return testo.strip().upper() if testo else ""

    def cerca_duplicati(self, nome: str, cognome: str, exclude_id: Optional[int] = None) -> List[Cliente]:
        """Cerca clienti con stesso nome e cognome (case-insensitive)"""
        query = self.db.query(Cliente).filter(
            func.upper(Cliente.nome) == self.normalizza_testo(nome),
            func.upper(Cliente.cognome) == self.normalizza_testo(cognome)
        )
        if exclude_id:
            query = query.filter(Cliente.id != exclude_id)
        return query.all()

    def crea_cliente(self, nome: str, cognome: str, telefono: str = None,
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
            duplicati = self.cerca_duplicati(nome, cognome)
            if duplicati:
                raise DuplicateWarning(
                    f"Esiste già un cliente con nome '{nome}' e cognome '{cognome}'. Vuoi crearlo comunque?",
                    duplicati
                )

        # Normalizza nome e cognome in maiuscolo
        cliente = Cliente(
            nome=self.normalizza_testo(nome),
            cognome=self.normalizza_testo(cognome),
            telefono=telefono,
            descrizione=descrizione
        )
        self.db.add(cliente)
        self.db.commit()
        self.db.refresh(cliente)
        return cliente

    def aggiorna_cliente(self, cliente_id: int, nome: str = None, cognome: str = None,
                        telefono: str = None, descrizione: str = None, force: bool = False) -> Cliente:
        """
        Aggiorna un cliente esistente
        Args:
            force: Se True, ignora l'avviso di duplicato e aggiorna comunque
        """
        cliente = self.db.query(Cliente).filter(Cliente.id == cliente_id).first()
        if not cliente:
            raise ValueError(f"Cliente con ID {cliente_id} non trovato")

        # Se cambiano nome o cognome, controlla duplicati
        if (nome or cognome) and not force:
            nuovo_nome = nome if nome else cliente.nome
            nuovo_cognome = cognome if cognome else cliente.cognome
            duplicati = self.cerca_duplicati(nuovo_nome, nuovo_cognome, exclude_id=cliente_id)
            if duplicati:
                raise DuplicateWarning(
                    f"Esiste già un cliente con nome '{nuovo_nome}' e cognome '{nuovo_cognome}'. Vuoi aggiornarlo comunque?",
                    duplicati
                )

        if nome is not None:
            cliente.nome = self.normalizza_testo(nome)
        if cognome is not None:
            cliente.cognome = self.normalizza_testo(cognome)
        if telefono is not None:
            cliente.telefono = telefono
        if descrizione is not None:
            cliente.descrizione = descrizione

        self.db.commit()
        self.db.refresh(cliente)
        return cliente

    def elimina_cliente(self, cliente_id: int) -> bool:
        """Elimina un cliente"""
        cliente = self.db.query(Cliente).filter(Cliente.id == cliente_id).first()
        if not cliente:
            raise ValueError(f"Cliente con ID {cliente_id} non trovato")

        self.db.delete(cliente)
        self.db.commit()
        return True

    def get_cliente(self, cliente_id: int) -> Optional[Cliente]:
        """Recupera un cliente per ID"""
        return self.db.query(Cliente).filter(Cliente.id == cliente_id).first()

    def get_tutti_clienti(self) -> List[Cliente]:
        """Recupera tutti i clienti"""
        return self.db.query(Cliente).all()

    def cerca_clienti(self, query: str) -> List[Cliente]:
        """
        Cerca clienti per nome, cognome o telefono (case-insensitive)
        """
        search_term = f"%{query.upper()}%"
        return self.db.query(Cliente).filter(
            (func.upper(Cliente.nome).like(search_term)) |
            (func.upper(Cliente.cognome).like(search_term)) |
            (func.upper(Cliente.telefono).like(search_term))
        ).all()
