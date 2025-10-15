"""
Gestionale - Interfaccia principale per la gestione del sistema
Fornisce un'interfaccia unificata per accedere a tutti i servizi
"""
from sqlalchemy.orm import Session
from services.cliente_service import ClienteService, DuplicateWarning as ClienteDuplicateWarning
from services.operaio_service import OperaioService, DuplicateWarning as OperaioDuplicateWarning
from services.materiale_service import MaterialeService
from services.progetto_service import ProgettoService
from services.progetto_giornaliero_service import ProgettoGiornalieroService, OrarioSovrappostoException
from typing import List, Optional, Dict, Any, Tuple
from datetime import date


class Gestionale:
    """
    Classe principale del gestionale per l'irrigazione.
    Fornisce accesso centralizzato a tutte le funzionalità di gestione.
    """

    def __init__(self, db: Session):
        self.db = db
        self.cliente_service = ClienteService()
        self.operaio_service = OperaioService()
        self.materiale_service = MaterialeService()
        self.progetto_service = ProgettoService()
        self.pg_service = ProgettoGiornalieroService()

    # ==================== CLIENTI ====================

    def aggiungi_cliente(self, nome: str, cognome: str, telefono: str = None,
                        descrizione: str = None, force: bool = False):
        """
        Aggiunge un nuovo cliente al sistema.
        Se force=False e esistono duplicati, solleva DuplicateWarning.
        """
        try:
            return self.cliente_service.crea_cliente(
                self.db, nome, cognome, telefono, descrizione, force
            )
        except ClienteDuplicateWarning as e:
            raise e
        except Exception as e:
            raise Exception(f"Errore durante l'aggiunta del cliente: {str(e)}")

    def modifica_cliente(self, cliente_id: int, nome: str = None, cognome: str = None,
                        telefono: str = None, descrizione: str = None, force: bool = False):
        """Modifica un cliente esistente"""
        try:
            return self.cliente_service.aggiorna_cliente(
                self.db, cliente_id, nome, cognome, telefono, descrizione, force
            )
        except ClienteDuplicateWarning as e:
            raise e
        except Exception as e:
            raise Exception(f"Errore durante la modifica del cliente: {str(e)}")

    def elimina_cliente(self, cliente_id: int):
        """Elimina un cliente"""
        return self.cliente_service.elimina_cliente(self.db, cliente_id)

    def cerca_clienti(self, query: str = None):
        """
        Cerca clienti per nome, cognome o telefono.
        Se query è None o vuota, restituisce tutti i clienti.
        """
        if query:
            return self.cliente_service.cerca_clienti(self.db, query)
        return self.cliente_service.get_tutti_clienti(self.db)

    def get_cliente(self, cliente_id: int):
        """Recupera un cliente per ID"""
        return self.cliente_service.get_cliente(self.db, cliente_id)

    # ==================== OPERAI ====================

    def aggiungi_operaio(self, nome: str, cognome: str, telefono: str = None,
                        note: str = None, force: bool = False):
        """
        Aggiunge un nuovo operaio al sistema.
        Se force=False e esistono duplicati, solleva DuplicateWarning.
        """
        try:
            return self.operaio_service.crea_operaio(
                self.db, nome, cognome, telefono, note, force
            )
        except OperaioDuplicateWarning as e:
            raise e
        except Exception as e:
            raise Exception(f"Errore durante l'aggiunta dell'operaio: {str(e)}")

    def modifica_operaio(self, operaio_id: int, nome: str = None, cognome: str = None,
                        telefono: str = None, note: str = None, force: bool = False):
        """Modifica un operaio esistente"""
        try:
            return self.operaio_service.aggiorna_operaio(
                self.db, operaio_id, nome, cognome, telefono, note, force
            )
        except OperaioDuplicateWarning as e:
            raise e
        except Exception as e:
            raise Exception(f"Errore durante la modifica dell'operaio: {str(e)}")

    def elimina_operaio(self, operaio_id: int):
        """Elimina un operaio"""
        return self.operaio_service.elimina_operaio(self.db, operaio_id)

    def cerca_operai(self, query: str = None):
        """
        Cerca operai per nome, cognome o telefono.
        Se query è None o vuota, restituisce tutti gli operai.
        """
        if query:
            return self.operaio_service.cerca_operai(self.db, query)
        return self.operaio_service.get_tutti_operai(self.db)

    def get_operaio(self, operaio_id: int):
        """Recupera un operaio per ID"""
        return self.operaio_service.get_operaio(self.db, operaio_id)

    # ==================== MATERIALI ====================

    def aggiungi_materiale(self, nome: str, prezzo_unitario: float = 0.0,
                          descrizione: str = None):
        """
        Aggiunge un nuovo materiale al sistema.
        Il nome deve essere unico (case-insensitive).
        Il prezzo_unitario viene impostato a 0 se non specificato.
        """
        try:
            return self.materiale_service.crea_materiale(
                self.db, nome, prezzo_unitario, descrizione
            )
        except Exception as e:
            raise Exception(f"Errore durante l'aggiunta del materiale: {str(e)}")

    def modifica_materiale(self, materiale_id: int, nome: str = None,
                          prezzo_unitario: float = None, descrizione: str = None):
        """Modifica un materiale esistente"""
        try:
            return self.materiale_service.aggiorna_materiale(
                self.db, materiale_id, nome, prezzo_unitario, descrizione
            )
        except Exception as e:
            raise Exception(f"Errore durante la modifica del materiale: {str(e)}")

    def elimina_materiale(self, materiale_id: int):
        """Elimina un materiale"""
        return self.materiale_service.elimina_materiale(self.db, materiale_id)

    def cerca_materiali(self, query: str = None):
        """
        Cerca materiali per nome o descrizione.
        Se query è None o vuota, restituisce tutti i materiali.
        """
        if query:
            return self.materiale_service.cerca_materiali(self.db, query)
        return self.materiale_service.get_tutti_materiali(self.db)

    def get_materiale(self, materiale_id: int):
        """Recupera un materiale per ID"""
        return self.materiale_service.get_materiale(self.db, materiale_id)

    def get_materiale_by_nome(self, nome: str):
        """Recupera un materiale per nome (case-insensitive)"""
        return self.materiale_service.get_materiale_by_nome(self.db, nome)

    # ==================== PROGETTI ====================

    def aggiungi_progetto(self, nome: str, cliente_id: int, via: str = None,
                         descrizione: str = None, data_inizio: date = None,
                         data_fine: date = None, stato: str = 'in_corso',
                         force_duplicato: bool = False):
        """
        Aggiunge un nuovo progetto al sistema.
        Args:
            nome: Nome del progetto (obbligatorio)
            cliente_id: ID del cliente (obbligatorio)
            via: Indirizzo del progetto
            descrizione: Descrizione del progetto
            data_inizio: Data di inizio (default: oggi)
            data_fine: Data di fine prevista
            stato: Stato del progetto (default: in_corso)
            force_duplicato: Se True, consente la creazione anche se duplicato per lo stesso cliente
        """
        try:
            return self.progetto_service.crea_progetto(
                self.db, nome, cliente_id, via, descrizione,
                data_inizio, data_fine, stato, force_duplicato
            )
        except Exception as e:
            raise Exception(f"Errore durante l'aggiunta del progetto: {str(e)}")

    def modifica_progetto(self, progetto_id: int, nome: str = None, via: str = None,
                         descrizione: str = None, data_inizio: date = None,
                         data_fine: date = None, stato: str = None, codice: str = None):
        """
        Modifica un progetto esistente
        Args:
            stato: Valori ammessi: in_corso, completato, sospeso, annullato
            codice: Codice fatturazione: DF (Da Fatturare), FA (Fatturato)
        """
        try:
            return self.progetto_service.aggiorna_progetto(
                self.db, progetto_id, nome, via, descrizione,
                data_inizio, data_fine, stato, codice
            )
        except Exception as e:
            raise Exception(f"Errore durante la modifica del progetto: {str(e)}")

    def elimina_progetto(self, progetto_id: int):
        """Elimina un progetto e tutti i dati associati"""
        return self.progetto_service.elimina_progetto(self.db, progetto_id)

    def get_progetto(self, progetto_id: int):
        """Recupera un progetto per ID"""
        return self.progetto_service.get_progetto(self.db, progetto_id)

    def cerca_progetti(self, query: str = None):
        """
        Cerca progetti per nome, via, descrizione o codice univoco.
        Se query è None o vuota, restituisce tutti i progetti.
        """
        if query:
            return self.progetto_service.cerca_progetti(self.db, query)
        return self.progetto_service.get_tutti_progetti(self.db)

    def get_progetti_cliente(self, cliente_id: int):
        """Recupera tutti i progetti di un cliente"""
        return self.progetto_service.get_progetti_per_cliente(self.db, cliente_id)

    def get_progetti_per_stato(self, stato: str):
        """
        Recupera tutti i progetti con un determinato stato
        Stati: in_corso, completato, sospeso, annullato
        """
        return self.progetto_service.get_progetti_per_stato(self.db, stato)

    def fattura_progetto(self, progetto_id: int):
        """Segna un progetto come fatturato (FA)"""
        return self.progetto_service.cambia_stato_fatturazione(self.db, progetto_id, 'FA')

    def segna_da_fatturare(self, progetto_id: int):
        """Segna un progetto come da fatturare (DF)"""
        return self.progetto_service.cambia_stato_fatturazione(self.db, progetto_id, 'DF')

    def completa_progetto(self, progetto_id: int, data_fine: date = None):
        """Completa un progetto impostando lo stato a 'completato' e la data fine"""
        return self.progetto_service.completa_progetto(self.db, progetto_id, data_fine)

    def calcola_prezzo_progetto(self, progetto_id: int):
        """Calcola il prezzo finale di un progetto basato sui materiali utilizzati"""
        progetto = self.get_progetto(progetto_id)
        if not progetto:
            raise ValueError(f"Progetto con ID {progetto_id} non trovato")
        return progetto.calcola_prezzo_finale()

    # ==================== PROGETTI GIORNALIERI / LAVORI ====================

    def crea_progetto_giornaliero(self, progetto_id: int, data: date, descrizione: str = None):
        """Crea una giornata di lavoro per un progetto alla data indicata"""
        return self.pg_service.crea_progetto_giornaliero(self.db, progetto_id, data, descrizione)

    def aggiorna_progetto_giornaliero(self, giornata_id: int, descrizione: Optional[str] = None):
        """Aggiorna la descrizione della giornata di lavoro"""
        return self.pg_service.aggiorna_progetto_giornaliero(self.db, giornata_id, descrizione)

    def prepara_giornata(self, progetto_id: int, data: date, descrizione: Optional[str],
                         assegnazioni: List[Dict[str, Any]]):
        """
        Prepara la creazione/aggiornamento di una giornata con più assegnazioni (doppia conferma).
        Non effettua salvataggi, ritorna un riepilogo con conflitti e lavori validi.
        """
        return self.pg_service.prepara_creazione_o_aggiornamento_giornata(
            self.db, progetto_id, data, descrizione, assegnazioni
        )

    def applica_giornata(self, progetto_id: int, data: date, descrizione: Optional[str],
                         assegnazioni: List[Dict[str, Any]], aggiorna_se_esiste: bool = True):
        """
        Applica (salva) la creazione/aggiornamento della giornata con le assegnazioni validate.
        Solleva OrarioSovrappostoException in caso di conflitti.
        """
        return self.pg_service.applica_creazione_o_aggiornamento_giornata(
            self.db, progetto_id, data, descrizione, assegnazioni, aggiorna_se_esiste
        )

    def aggiungi_lavoro_operaio(self, giornata_id: int, operaio_id: int,
                                ora_inizio: str, ora_fine: str, mezzo: str = None,
                                descrizione: str = None, force: bool = False):
        """Aggiunge un lavoro operaio con controllo sovrapposizioni"""
        return self.pg_service.aggiungi_lavoro_operaio(
            self.db, giornata_id, operaio_id, ora_inizio, ora_fine, mezzo, descrizione, force
        )

    def get_progetti_giornalieri_per_data(self, data: date):
        return self.pg_service.get_progetti_giornalieri_per_data(self.db, data)

    def get_lavori_operaio_per_data(self, operaio_id: int, data: date):
        return self.pg_service.get_lavori_operaio_per_data(self.db, operaio_id, data)

    def get_disponibilita_operaio(self, operaio_id: int, data: date):
        return self.pg_service.get_disponibilita_operaio(self.db, operaio_id, data)

    def get_tot_ore_operaio_intervallo(self, operaio_id: int, data_inizio: date, data_fine: date) -> float:
        """Report: totale ore lavorate da un operaio in un intervallo [data_inizio, data_fine]"""
        return self.pg_service.get_tot_ore_operaio_intervallo(self.db, operaio_id, data_inizio, data_fine)

    def get_progetti_giornalieri_per_progetto(self, progetto_id: int):
        return self.pg_service.get_progetti_giornalieri_per_progetto(self.db, progetto_id)

    def get_progetto_giornaliero(self, giornata_id: int):
        return self.pg_service.get_progetto_giornaliero(self.db, giornata_id)

    def get_progetti_per_operaio(self, operaio_id: int):
        """Elenco progetti a cui ha lavorato l'operaio"""
        return self.pg_service.get_progetti_per_operaio(self.db, operaio_id)

    def get_giornate_operaio_per_progetto(self, operaio_id: int, progetto_id: int):
        """Elenco giornate di un progetto specifico su cui ha lavorato l'operaio"""
        return self.pg_service.get_giornate_operaio_per_progetto(self.db, operaio_id, progetto_id)

    def get_dettaglio_giornata(self, giornata_id: int):
        """Dettaglio giornata con lavori, materiali e allegati"""
        return self.pg_service.get_dettaglio_giornata(self.db, giornata_id)

    # --- Materiali e Allegati sulla giornata ---

    def aggiungi_materiale_giornata(self, giornata_id: int, materiale_id: int, quantita: int,
                                    assegna_anche_al_progetto: bool = True):
        return self.pg_service.aggiungi_materiale_a_giornata(
            self.db, giornata_id, materiale_id, quantita, assegna_anche_al_progetto
        )

    def rimuovi_materiale_giornata(self, materiale_usato_id: int):
        return self.pg_service.rimuovi_materiale_giornata(self.db, materiale_usato_id)

    def get_materiali_giornata(self, giornata_id: int):
        return self.pg_service.get_materiali_giornata(self.db, giornata_id)

    def aggiungi_bolla_giornata(self, giornata_id: int, path: str):
        return self.pg_service.aggiungi_bolla(self.db, giornata_id, path)

    def aggiungi_buono_giornata(self, giornata_id: int, path: str):
        return self.pg_service.aggiungi_buono(self.db, giornata_id, path)

    # --- Convenienze per flusso "modifica per data" ---
    def get_or_create_progetto_giornaliero(self, progetto_id: int, data: date, descrizione: Optional[str] = None):
        """Ritorna (giornata, created). Se non esiste, la crea; se esiste, opzionalmente aggiorna descrizione."""
        return self.pg_service.get_or_create_progetto_giornaliero(self.db, progetto_id, data, descrizione)

    # --- Eliminazione giornata ---
    def elimina_progetto_giornaliero(self, giornata_id: int) -> bool:
        """Elimina una giornata e dati associati (lavori/materiali/allegati)."""
        return self.pg_service.elimina_progetto_giornaliero(self.db, giornata_id)
