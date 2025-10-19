"""
Service per la gestione dei Progetti
Implementa CRUD per i progetti con validazione e gestione relazioni
"""
from sqlalchemy.orm import Session
from sqlalchemy import func
from entity.models import Progetto, Cliente
from typing import List, Optional
from datetime import date


class ProgettoDuplicatoWarning(Exception):
    """
    Eccezione/Warning sollevata quando si tenta di creare un progetto duplicato per un cliente.
    Contiene informazioni sul progetto esistente e permette di forzare la creazione.
    """
    def __init__(self, message: str, progetto_esistente: Progetto):
        self.message = message
        self.progetto_esistente = progetto_esistente
        super().__init__(self.message)


class ProgettoService:

    def __init__(self, db: Session):
        self.db = db

    def normalizza_testo(self, testo: str) -> str:
        """Converte il testo in maiuscolo per standardizzazione"""
        return testo.strip().upper() if testo else ""

    def genera_codice_univoco(self, cliente: Cliente, nome_progetto: str, data_inizio: date) -> str:
        """
        Genera codice univoco: INIZIALI_NOMEPROGETTO_DATA
        Esempio: MR_GIARDINO_20231015
        """
        iniziali = f"{cliente.nome[0]}{cliente.cognome[0]}"
        nome_pulito = nome_progetto.replace(" ", "_").upper()[:20]
        data_str = data_inizio.strftime("%Y%m%d")
        return f"{iniziali}_{nome_pulito}_{data_str}"

    def esiste_progetto_per_cliente(self, cliente_id: int, nome: str, exclude_id: Optional[int] = None) -> Optional[Progetto]:
        """
        Verifica se esiste già un progetto con lo stesso nome per questo cliente (case-insensitive)
        Returns: Il progetto esistente se trovato, altrimenti None
        """
        query = self.db.query(Progetto).filter(
            Progetto.cliente_id == cliente_id,
            func.upper(Progetto.nome) == self.normalizza_testo(nome)
        )
        if exclude_id:
            query = query.filter(Progetto.id != exclude_id)
        return query.first()

    def crea_progetto(self, nome: str, cliente_id: int, via: str = None,
                     descrizione: str = None, data_inizio: date = None,
                     data_fine: date = None, stato: str = 'in_corso',
                     force_duplicato: bool = False) -> Progetto:
        """
        Crea un nuovo progetto
        Args:
            nome: Nome del progetto (obbligatorio)
            cliente_id: ID del cliente (obbligatorio)
            via: Indirizzo del progetto
            descrizione: Descrizione del progetto
            data_inizio: Data di inizio (NON impostata automaticamente se None)
            data_fine: Data di fine prevista
            stato: Stato del progetto (default: in_corso)
            force_duplicato: Se True, crea il progetto anche se esiste già uno con lo stesso nome per il cliente
        Raises:
            ValueError: Se il cliente non esiste
            ProgettoDuplicatoWarning: Se il progetto esiste già e force_duplicato=False
        """
        if not nome:
            raise ValueError("Il nome del progetto è obbligatorio")

        # Verifica che il cliente esista
        cliente = self.db.query(Cliente).filter(Cliente.id == cliente_id).first()
        if not cliente:
            raise ValueError(f"Cliente con ID {cliente_id} non trovato")

        # Controlla se esiste già un progetto con questo nome per questo cliente
        progetto_esistente = self.esiste_progetto_per_cliente(cliente_id, nome)
        if progetto_esistente and not force_duplicato:
            messaggio = (
                f"⚠️  ATTENZIONE: Esiste già un progetto con nome '{nome}' per il cliente "
                f"{cliente.nome} {cliente.cognome}.\n"
                f"   • Progetto esistente ID: {progetto_esistente.id}\n"
                f"   • Via: {progetto_esistente.via or 'N/A'}\n"
                f"   • Stato: {progetto_esistente.stato}\n"
                f"   • Data inizio: {progetto_esistente.data_inizio or 'N/A'}\n\n"
                f"Vuoi creare comunque un progetto duplicato?"
            )
            raise ProgettoDuplicatoWarning(messaggio, progetto_esistente)

        # Imposta data_inizio: NON impostare automaticamente se None (verrà definita successivamente)
        # Genera codice univoco usando la data odierna se data_inizio non è ancora definita
        data_per_codice = data_inizio or date.today()

        # Genera codice univoco
        codice_univoco = self.genera_codice_univoco(cliente, nome, data_per_codice)

        # Normalizza nome in maiuscolo
        progetto = Progetto(
            nome=self.normalizza_testo(nome),
            cliente_id=cliente_id,
            via=via,
            descrizione=descrizione,
            data_inizio=data_inizio,  # può essere None e verrà impostata in seguito
            data_fine=data_fine,
            stato=stato,
            # Fatturazione consentita solo se COMPLETATO: default None, oppure 'DF' se già completato
            codice=('DF' if stato == 'completato' else None),
            codice_univoco=codice_univoco
        )
        self.db.add(progetto)
        self.db.commit()
        self.db.refresh(progetto)
        return progetto

    def aggiorna_progetto(self, progetto_id: int, nome: str = None,
                         via: str = None, descrizione: str = None,
                         data_inizio: date = None, data_fine: date = None,
                         stato: str = None, codice: str = None) -> Progetto:
        """
        Aggiorna un progetto esistente
        """
        progetto = self.db.query(Progetto).filter(Progetto.id == progetto_id).first()
        if not progetto:
            raise ValueError(f"Progetto con ID {progetto_id} non trovato")

        # Se il progetto è completato, consenti la modifica SOLO di:
        # nome, data_inizio, data_fine, descrizione e fatturazione (codice DF/FA)
        if progetto.stato == 'completato':
            if via is not None:
                raise ValueError("Progetto completato: non è consentito modificare il campo 'via'")
            # Lo stato non può tornare indietro; se viene passato 'completato' è idempotente
            if stato is not None and stato != 'completato':
                raise ValueError("Progetto già completato: non è possibile cambiare lo stato")

        # Se cambia il nome, controlla unicità per il cliente
        if nome is not None and self.normalizza_testo(nome) != progetto.nome:
            progetto_duplicato = self.esiste_progetto_per_cliente(progetto.cliente_id, nome, exclude_id=progetto_id)
            if progetto_duplicato:
                raise ValueError(
                    f"Esiste già un progetto '{nome}' per questo cliente (ID: {progetto_duplicato.id}). "
                    f"Impossibile rinominare."
                )
            progetto.nome = self.normalizza_testo(nome)
            # Rigenera codice univoco se cambia nome o data inizio
            if progetto.data_inizio:
                progetto.codice_univoco = self.genera_codice_univoco(
                    progetto.cliente, nome, progetto.data_inizio
                )

        if via is not None:
            progetto.via = via
        if descrizione is not None:
            progetto.descrizione = descrizione
        if data_inizio is not None:
            progetto.data_inizio = data_inizio
            # Rigenera codice univoco
            progetto.codice_univoco = self.genera_codice_univoco(
                progetto.cliente, progetto.nome, data_inizio
            )
        if data_fine is not None:
            progetto.data_fine = data_fine

        # Aggiorna stato prima di gestire la fatturazione
        if stato is not None:
            # Se il progetto è già completato, non è più permesso tornare indietro
            if progetto.stato == 'completato' and stato != 'completato':
                raise ValueError("Progetto già completato: non è possibile cambiare lo stato")
            if stato not in ['in_corso', 'completato', 'sospeso', 'annullato']:
                raise ValueError(f"Stato non valido: {stato}. Valori ammessi: in_corso, completato, sospeso, annullato")
            progetto.stato = stato
            # Se passa a completato e non ha codice, imposta 'DF'. Se esce da completato, azzera fatturazione
            if stato == 'completato':
                if progetto.codice is None:
                    progetto.codice = 'DF'
            else:
                progetto.codice = None

        # Gestione fatturazione (consentita solo se completato)
        if codice is not None:
            if codice not in ['DF', 'FA']:
                raise ValueError(f"Codice fatturazione non valido: {codice}. Valori ammessi: DF, FA")
            if progetto.stato != 'completato':
                raise ValueError("La fatturazione (DF/FA) è disponibile solo per progetti con stato 'completato'")
            progetto.codice = codice

        self.db.commit()
        self.db.refresh(progetto)
        return progetto

    def elimina_progetto(self, progetto_id: int) -> bool:
        """Elimina un progetto e tutti i dati associati (cascade)"""
        progetto = self.db.query(Progetto).filter(Progetto.id == progetto_id).first()
        if not progetto:
            raise ValueError(f"Progetto con ID {progetto_id} non trovato")

        self.db.delete(progetto)
        self.db.commit()
        return True

    def get_progetto(self, progetto_id: int) -> Optional[Progetto]:
        """Recupera un progetto per ID"""
        return self.db.query(Progetto).filter(Progetto.id == progetto_id).first()

    def get_tutti_progetti(self) -> List[Progetto]:
        """Recupera tutti i progetti"""
        return self.db.query(Progetto).all()

    def get_progetti_per_cliente(self, cliente_id: int) -> List[Progetto]:
        """Recupera tutti i progetti di un cliente"""
        return self.db.query(Progetto).filter(Progetto.cliente_id == cliente_id).all()

    def get_progetti_per_stato(self, stato: str) -> List[Progetto]:
        """Recupera tutti i progetti con un determinato stato"""
        return self.db.query(Progetto).filter(Progetto.stato == stato).all()

    def cerca_progetti(self, query: str) -> List[Progetto]:
        """
        Cerca progetti per nome, via, descrizione o codice univoco (case-insensitive)
        """
        search_term = f"%{query.upper()}%"
        return self.db.query(Progetto).filter(
            (func.upper(Progetto.nome).like(search_term)) |
            (func.upper(Progetto.via).like(search_term)) |
            (func.upper(Progetto.descrizione).like(search_term)) |
            (func.upper(Progetto.codice_univoco).like(search_term))
        ).all()

    def cambia_stato_fatturazione(self, progetto_id: int, nuovo_codice: str) -> Progetto:
        """
        Cambia lo stato di fatturazione del progetto
        Args:
            progetto_id: ID del progetto
            nuovo_codice: 'DF' (Da Fatturare) o 'FA' (Fatturato)
        """
        if nuovo_codice not in ['DF', 'FA']:
            raise ValueError("Codice fatturazione non valido. Usare 'DF' o 'FA'")

        progetto = self.db.query(Progetto).filter(Progetto.id == progetto_id).first()
        if not progetto:
            raise ValueError(f"Progetto con ID {progetto_id} non trovato")
        if progetto.stato != 'completato':
            raise ValueError("La fatturazione (DF/FA) è disponibile solo per progetti con stato 'completato'")

        progetto.codice = nuovo_codice
        self.db.commit()
        self.db.refresh(progetto)
        return progetto

    def completa_progetto(self, progetto_id: int, data_fine: date = None) -> Progetto:
        """
        Completa un progetto impostando lo stato a 'completato' e la data fine
        """
        progetto = self.db.query(Progetto).filter(Progetto.id == progetto_id).first()
        if not progetto:
            raise ValueError(f"Progetto con ID {progetto_id} non trovato")

        progetto.stato = 'completato'
        if data_fine is None:
            data_fine = date.today()
        progetto.data_fine = data_fine
        # Se non ha ancora un codice di fatturazione, imposta 'DF' (da fatturare)
        if progetto.codice is None:
            progetto.codice = 'DF'

        self.db.commit()
        self.db.refresh(progetto)
        return progetto
