"""
Service per la gestione dei Progetti Giornalieri e LavoroOperaio
Gestisce la schedulazione degli operai con controllo sovrapposizioni orarie
"""
from sqlalchemy.orm import Session
from entity.models import ProgettoGiornaliero, LavoroOperaio, Progetto, Operaio
from typing import List, Optional, Tuple, Dict, Any
from datetime import date
# Import aggiuntivi per materiali e allegati
from entity.models import Materiale, MaterialeUtilizzato, Bolla, Buono


class OrarioSovrappostoException(Exception):
    """Eccezione sollevata quando un operaio ha orari sovrapposti"""
    def __init__(self, message: str, lavori_sovrapposti: List):
        self.message = message
        self.lavori_sovrapposti = lavori_sovrapposti
        super().__init__(self.message)


class ProgettoGiornalieroService:

    @staticmethod
    def _verifica_non_completato(progetto: Progetto):
        """Solleva eccezione se il progetto è completato (blocca modifiche)."""
        if progetto and progetto.stato == 'completato':
            raise ValueError("Progetto completato: non è possibile creare/modificare giornate, lavori o allegati")

    @staticmethod
    def converti_ora_str_a_minuti(ora_str: str) -> int:
        """Converte una stringa HH:MM in minuti dall'inizio della giornata, validando range."""
        try:
            if not isinstance(ora_str, str) or ":" not in ora_str:
                raise ValueError
            ore_str, minuti_str = ora_str.split(":", 1)
            ore, minuti = int(ore_str), int(minuti_str)
            if not (0 <= ore <= 23) or not (0 <= minuti <= 59):
                raise ValueError
            return ore * 60 + minuti
        except Exception:
            raise ValueError(f"Formato ora non valido: {ora_str}. Usa HH:MM con valori 00-23 e 00-59")

    @staticmethod
    def calcola_ore_lavorate(ora_inizio: str, ora_fine: str) -> float:
        """Calcola le ore lavorate da ora_inizio a ora_fine"""
        try:
            minuti_inizio = ProgettoGiornalieroService.converti_ora_str_a_minuti(ora_inizio)
            minuti_fine = ProgettoGiornalieroService.converti_ora_str_a_minuti(ora_fine)

            if minuti_fine <= minuti_inizio:
                raise ValueError("L'ora di fine deve essere successiva all'ora di inizio")

            minuti_totali = minuti_fine - minuti_inizio
            return round(minuti_totali / 60.0, 2)
        except Exception as e:
            raise ValueError(f"Errore nel calcolo delle ore: {str(e)}")

    @staticmethod
    def _valida_mezzo(mezzo: Optional[Any]) -> Optional[str]:
        """Valida il campo mezzo. Accetta None o un intero/stringa 1..100. Ritorna stringa normalizzata o None."""
        if mezzo is None:
            return None
        # Consenti stringhe/intersi, normalizza a stringa
        try:
            val = int(str(mezzo).strip())
            if val < 1 or val > 100:
                raise ValueError
            return str(val)
        except Exception:
            raise ValueError("Il campo 'mezzo' deve essere un numero intero compreso tra 1 e 100")

    @staticmethod
    def verifica_sovrapposizione_orari(operaio_id: int, data: date, ora_inizio: str,
                                       ora_fine: str, db: Session, exclude_lavoro_id: Optional[int] = None) -> Tuple[bool, List]:
        """
        Verifica se l'operaio ha già un lavoro che si sovrappone con l'orario specificato nella stessa data.

        Returns:
            Tuple[bool, List]: (ha_sovrapposizione, lista_lavori_sovrapposti)
        """
        # Converti gli orari in minuti
        inizio_nuovo = ProgettoGiornalieroService.converti_ora_str_a_minuti(ora_inizio)
        fine_nuovo = ProgettoGiornalieroService.converti_ora_str_a_minuti(ora_fine)

        # Cerca tutti i lavori dell'operaio in quella data
        query = db.query(LavoroOperaio).join(ProgettoGiornaliero).filter(
            LavoroOperaio.operaio_id == operaio_id,
            ProgettoGiornaliero.data == data
        )

        if exclude_lavoro_id:
            query = query.filter(LavoroOperaio.id != exclude_lavoro_id)

        lavori_esistenti = query.all()

        lavori_sovrapposti = []
        for lavoro in lavori_esistenti:
            if lavoro.ora_inizio and lavoro.ora_fine:
                inizio_esistente = ProgettoGiornalieroService.converti_ora_str_a_minuti(lavoro.ora_inizio)
                fine_esistente = ProgettoGiornalieroService.converti_ora_str_a_minuti(lavoro.ora_fine)

                # Verifica sovrapposizione: i due intervalli si sovrappongono se:
                # inizio_nuovo < fine_esistente AND fine_nuovo > inizio_esistente
                if inizio_nuovo < fine_esistente and fine_nuovo > inizio_esistente:
                    lavori_sovrapposti.append(lavoro)

        return (len(lavori_sovrapposti) > 0, lavori_sovrapposti)

    # --- Giornata: crea o ottieni ---
    @staticmethod
    def get_or_create_progetto_giornaliero(db: Session, progetto_id: int, data: date,
                                           descrizione: str | None = None) -> Tuple[ProgettoGiornaliero, bool]:
        """
        Ritorna (giornata, created). Se la giornata esiste già per quel progetto+data, la restituisce (created=False).
        Se non esiste, la crea (created=True). Se descrizione è fornita e la giornata esiste, aggiorna la descrizione.
        """
        progetto = db.query(Progetto).filter(Progetto.id == progetto_id).first()
        if not progetto:
            raise ValueError(f"Progetto con ID {progetto_id} non trovato")

        # Blocco creazione/modifica su progetti completati
        if progetto.stato == 'completato':
            # Se la giornata esiste già, consentiamo solo la lettura (nessun update descrizione)
            g = db.query(ProgettoGiornaliero).filter(
                ProgettoGiornaliero.progetto_id == progetto_id,
                ProgettoGiornaliero.data == data
            ).first()
            if g:
                return g, False
            raise ValueError("Progetto completato: non è possibile creare nuove giornate")

        giornata = db.query(ProgettoGiornaliero).filter(
            ProgettoGiornaliero.progetto_id == progetto_id,
            ProgettoGiornaliero.data == data
        ).first()
        if giornata:
            if descrizione is not None:
                giornata.descrizione = descrizione
                db.commit()
                db.refresh(giornata)
            return giornata, False

        # Crea
        nuova = ProgettoGiornaliero(progetto_id=progetto_id, data=data, descrizione=descrizione)
        db.add(nuova)
        db.commit()
        db.refresh(nuova)
        return nuova, True

    @staticmethod
    def crea_progetto_giornaliero(db: Session, progetto_id: int, data: date,
                                  descrizione: str = None) -> ProgettoGiornaliero:
        """
        Crea un nuovo progetto giornaliero
        """
        # Verifica che il progetto esista
        progetto = db.query(Progetto).filter(Progetto.id == progetto_id).first()
        if not progetto:
            raise ValueError(f"Progetto con ID {progetto_id} non trovato")
        # Blocco per progetto completato
        ProgettoGiornalieroService._verifica_non_completato(progetto)

        # Verifica se esiste già un progetto giornaliero per questa data
        esistente = db.query(ProgettoGiornaliero).filter(
            ProgettoGiornaliero.progetto_id == progetto_id,
            ProgettoGiornaliero.data == data
        ).first()

        if esistente:
            raise ValueError(f"Esiste già un progetto giornaliero per il progetto '{progetto.nome}' in data {data}")

        progetto_giornaliero = ProgettoGiornaliero(
            progetto_id=progetto_id,
            data=data,
            descrizione=descrizione
        )

        db.add(progetto_giornaliero)
        db.commit()
        db.refresh(progetto_giornaliero)
        return progetto_giornaliero

    @staticmethod
    def aggiorna_progetto_giornaliero(db: Session, giornata_id: int, descrizione: Optional[str] = None) -> ProgettoGiornaliero:
        """Aggiorna i campi base della giornata (attualmente solo descrizione)."""
        g = db.query(ProgettoGiornaliero).filter(ProgettoGiornaliero.id == giornata_id).first()
        if not g:
            raise ValueError(f"Progetto giornaliero con ID {giornata_id} non trovato")
        # Blocco su progetto completato
        ProgettoGiornalieroService._verifica_non_completato(g.progetto)
        if descrizione is not None:
            g.descrizione = descrizione
        db.commit()
        db.refresh(g)
        return g

    @staticmethod
    def elimina_progetto_giornaliero(db: Session, giornata_id: int) -> bool:
        """Elimina una giornata di lavoro e tutti i dati associati (lavori, materiali, allegati)"""
        g = db.query(ProgettoGiornaliero).filter(ProgettoGiornaliero.id == giornata_id).first()
        if not g:
            raise ValueError(f"Progetto giornaliero con ID {giornata_id} non trovato")
        # Blocco su progetto completato
        ProgettoGiornalieroService._verifica_non_completato(g.progetto)
        db.delete(g)
        db.commit()
        return True

    @staticmethod
    def aggiungi_lavoro_operaio(db: Session, giornata_id: int, operaio_id: int,
                               ora_inizio: str, ora_fine: str, mezzo: str = None,
                               descrizione: str = None, force: bool = False) -> LavoroOperaio:
        """
        Aggiunge un lavoro di un operaio a un progetto giornaliero.
        Controlla che non ci siano sovrapposizioni di orari.

        Args:
            force: Se True, ignora l'avviso di sovrapposizione (per debug, sconsigliato)
        """
        # Verifica che la giornata esista
        giornata = db.query(ProgettoGiornaliero).filter(ProgettoGiornaliero.id == giornata_id).first()
        if not giornata:
            raise ValueError(f"Progetto giornaliero con ID {giornata_id} non trovato")
        # Blocco su progetto completato
        ProgettoGiornalieroService._verifica_non_completato(giornata.progetto)

        # Verifica che l'operaio esista
        operaio = db.query(Operaio).filter(Operaio.id == operaio_id).first()
        if not operaio:
            raise ValueError(f"Operaio con ID {operaio_id} non trovato")

        # Calcola le ore lavorate
        ore_lavorate = ProgettoGiornalieroService.calcola_ore_lavorate(ora_inizio, ora_fine)

        # Verifica sovrapposizioni orarie
        if not force:
            ha_sovrapposizione, lavori_sovrapposti = ProgettoGiornalieroService.verifica_sovrapposizione_orari(
                operaio_id, giornata.data, ora_inizio, ora_fine, db
            )

            if ha_sovrapposizione:
                dettagli_sovrapposizioni = []
                for lavoro in lavori_sovrapposti:
                    prog_nome = lavoro.giornata.progetto.nome if lavoro.giornata else "N/A"
                    dettagli_sovrapposizioni.append(
                        f"  • Progetto '{prog_nome}': {lavoro.ora_inizio}-{lavoro.ora_fine}"
                    )

                messaggio = (
                    f"⚠️  ATTENZIONE: L'operaio {operaio.nome} {operaio.cognome} "
                    f"ha già lavori programmati in data {giornata.data} che si sovrappongono:\n"
                    + "\n".join(dettagli_sovrapposizioni)
                )
                raise OrarioSovrappostoException(messaggio, lavori_sovrapposti)

        # Valida mezzo opzionale
        mezzo_norm = ProgettoGiornalieroService._valida_mezzo(mezzo)

        # Crea il lavoro
        lavoro = LavoroOperaio(
            operaio_id=operaio_id,
            giornata_id=giornata_id,
            data=giornata.data,
            ora_inizio=ora_inizio,
            ora_fine=ora_fine,
            ore_lavorate=ore_lavorate,
            mezzo=mezzo_norm,
            descrizione=descrizione
        )

        db.add(lavoro)
        db.commit()
        db.refresh(lavoro)
        return lavoro

    @staticmethod
    def modifica_lavoro_operaio(db: Session, lavoro_id: int, ora_inizio: str = None,
                               ora_fine: str = None, mezzo: str = None,
                               descrizione: str = None) -> LavoroOperaio:
        """Modifica un lavoro operaio esistente"""
        lavoro = db.query(LavoroOperaio).filter(LavoroOperaio.id == lavoro_id).first()
        if not lavoro:
            raise ValueError(f"Lavoro con ID {lavoro_id} non trovato")
        # Blocco su progetto completato
        ProgettoGiornalieroService._verifica_non_completato(lavoro.giornata.progetto if lavoro.giornata else None)

        # Se cambiano gli orari, verifica sovrapposizioni
        if ora_inizio or ora_fine:
            nuovo_inizio = ora_inizio if ora_inizio else lavoro.ora_inizio
            nuovo_fine = ora_fine if ora_fine else lavoro.ora_fine

            # Ricalcola ore lavorate
            ore_lavorate = ProgettoGiornalieroService.calcola_ore_lavorate(nuovo_inizio, nuovo_fine)

            # Verifica sovrapposizioni (escludendo questo lavoro)
            ha_sovrapposizione, lavori_sovrapposti = ProgettoGiornalieroService.verifica_sovrapposizione_orari(
                lavoro.operaio_id, lavoro.data, nuovo_inizio, nuovo_fine, db, exclude_lavoro_id=lavoro_id
            )

            if ha_sovrapposizione:
                operaio = lavoro.operaio
                dettagli = []
                for l in lavori_sovrapposti:
                    prog_nome = l.giornata.progetto.nome if l.giornata else "N/A"
                    dettagli.append(f"  • Progetto '{prog_nome}': {l.ora_inizio}-{l.ora_fine}")

                messaggio = (
                    f"⚠️  ATTENZIONE: Modifica non possibile. "
                    f"L'operaio {operaio.nome} {operaio.cognome} ha già lavori che si sovrappongono:\n"
                    + "\n".join(dettagli)
                )
                raise OrarioSovrappostoException(messaggio, lavori_sovrapposti)

            lavoro.ora_inizio = nuovo_inizio
            lavoro.ora_fine = nuovo_fine
            lavoro.ore_lavorate = ore_lavorate

        if mezzo is not None:
            lavoro.mezzo = ProgettoGiornalieroService._valida_mezzo(mezzo)
        if descrizione is not None:
            lavoro.descrizione = descrizione

        db.commit()
        db.refresh(lavoro)
        return lavoro

    @staticmethod
    def elimina_lavoro_operaio(db: Session, lavoro_id: int) -> bool:
        """Elimina un lavoro operaio"""
        lavoro = db.query(LavoroOperaio).filter(LavoroOperaio.id == lavoro_id).first()
        if not lavoro:
            raise ValueError(f"Lavoro con ID {lavoro_id} non trovato")
        # Blocco su progetto completato
        ProgettoGiornalieroService._verifica_non_completato(lavoro.giornata.progetto if lavoro.giornata else None)

        db.delete(lavoro)
        db.commit()
        return True

    # --- Pre-verifica e flusso "doppia conferma" ---
    @staticmethod
    def verifica_assegnazioni_multiple(db: Session, data: date, assegnazioni: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """
        Verifica un insieme di assegnazioni (operaio_id, ora_inizio, ora_fine, opzionali mezzo/descrizione)
        per la data specificata. Ritorna (valide, conflitti). Ogni conflitto include dettagli progetto e slot.
        Non effettua alcuna persistenza.
        """
        valide: List[Dict[str, Any]] = []
        conflitti: List[Dict[str, Any]] = []

        for a in assegnazioni or []:
            operaio_id = a.get("operaio_id")
            ora_inizio = a.get("ora_inizio")
            ora_fine = a.get("ora_fine")
            mezzo = a.get("mezzo")
            descr = a.get("descrizione")

            # Validazioni base
            if not operaio_id or not ora_inizio or not ora_fine:
                conflitti.append({
                    "tipo": "input_non_valido",
                    "dettaglio": "operaio_id, ora_inizio e ora_fine sono obbligatori",
                    "assegnazione": a,
                })
                continue

            # Valida tempi/mezzo
            try:
                ProgettoGiornalieroService.calcola_ore_lavorate(ora_inizio, ora_fine)
                mezzo_norm = ProgettoGiornalieroService._valida_mezzo(mezzo)
            except Exception as e:
                conflitti.append({
                    "tipo": "validazione",
                    "dettaglio": str(e),
                    "assegnazione": a,
                })
                continue

            # Check sovrapposizioni
            ha_sovrapp, lavori_sovr = ProgettoGiornalieroService.verifica_sovrapposizione_orari(
                operaio_id, data, ora_inizio, ora_fine, db
            )
            if ha_sovrapp:
                conflitti.append({
                    "tipo": "sovrapposizione",
                    "assegnazione": a,
                    "lavori_sovrapposti": [
                        {
                            "progetto": l.giornata.progetto.nome if l.giornata and l.giornata.progetto else "N/A",
                            "giornata_id": l.giornata_id,
                            "ora_inizio": l.ora_inizio,
                            "ora_fine": l.ora_fine,
                        }
                        for l in lavori_sovr
                    ]
                })
            else:
                valida = {
                    "operaio_id": operaio_id,
                    "ora_inizio": ora_inizio,
                    "ora_fine": ora_fine,
                    "ore_lavorate": ProgettoGiornalieroService.calcola_ore_lavorate(ora_inizio, ora_fine),
                    "mezzo": mezzo_norm,
                    "descrizione": descr,
                }
                valide.append(valida)

        return valide, conflitti

    @staticmethod
    def prepara_creazione_o_aggiornamento_giornata(db: Session, progetto_id: int, data: date,
                                                    descrizione: Optional[str],
                                                    assegnazioni: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Prepara la creazione/aggiornamento di una giornata: verifica operai disponibili e raccoglie conflitti.
        Non scrive su DB. Utile per mostrare un riepilogo da confermare (doppia conferma lato UI).
        """
        progetto = db.query(Progetto).filter(Progetto.id == progetto_id).first()
        if not progetto:
            raise ValueError(f"Progetto con ID {progetto_id} non trovato")

        # Esistenza giornata
        esistente = db.query(ProgettoGiornaliero).filter(
            ProgettoGiornaliero.progetto_id == progetto_id,
            ProgettoGiornaliero.data == data
        ).first()

        valide, conflitti = ProgettoGiornalieroService.verifica_assegnazioni_multiple(db, data, assegnazioni)

        riepilogo = {
            "progetto": {
                "id": progetto.id,
                "nome": progetto.nome,
                "cliente": f"{progetto.cliente.nome} {progetto.cliente.cognome}" if progetto.cliente else None,
                "stato": progetto.stato,
                "completato": progetto.stato == 'completato',
            },
            "giornata": {
                "data": data.isoformat(),
                "esistente": bool(esistente),
                "descrizione": descrizione,
                "giornata_id": esistente.id if esistente else None,
            },
            "lavori_validi": valide,
            "conflitti": conflitti,
            "tot_ore": round(sum(v["ore_lavorate"] for v in valide), 2),
            "num_operai": len({v["operaio_id"] for v in valide}),
        }
        return riepilogo

    @staticmethod
    def applica_creazione_o_aggiornamento_giornata(db: Session, progetto_id: int, data: date,
                                                    descrizione: Optional[str],
                                                    assegnazioni: List[Dict[str, Any]],
                                                    aggiorna_se_esiste: bool = True) -> ProgettoGiornaliero:
        """
        Applica la creazione/aggiornamento della giornata: crea la giornata se mancante (o aggiorna la descrizione)
        e inserisce tutti i lavori validi. Se sono presenti conflitti, solleva OrarioSovrappostoException con dettagli.
        """
        # Pre-check progetto
        progetto = db.query(Progetto).filter(Progetto.id == progetto_id).first()
        if not progetto:
            raise ValueError(f"Progetto con ID {progetto_id} non trovato")
        ProgettoGiornalieroService._verifica_non_completato(progetto)

        # Pre-check assegnazioni
        valide, conflitti = ProgettoGiornalieroService.verifica_assegnazioni_multiple(db, data, assegnazioni)
        if conflitti:
            # Prepara messaggio dettagliato con elenco conflitti
            det = []
            for c in conflitti:
                if c.get("tipo") == "sovrapposizione":
                    ass = c.get("assegnazione", {})
                    det.append(
                        "Operaio ID {oid} non disponibile {i}-{f}. Occupato su: \n{lst}".format(
                            oid=ass.get("operaio_id"),
                            i=ass.get("ora_inizio"),
                            f=ass.get("ora_fine"),
                            lst="\n".join([
                                f"   • Progetto '{x['progetto']}' ({x['ora_inizio']}-{x['ora_fine']})"
                                for x in c.get("lavori_sovrapposti", [])
                            ])
                        )
                    )
                else:
                    det.append(f"Assegnazione non valida: {c.get('dettaglio')}")

            raise OrarioSovrappostoException(
                "\n".join(["Conflitti rilevati nelle assegnazioni:"] + det),
                lavori_sovrapposti=[]
            )

        # Crea/ottieni giornata
        giornata = db.query(ProgettoGiornaliero).filter(
            ProgettoGiornaliero.progetto_id == progetto_id,
            ProgettoGiornaliero.data == data
        ).first()

        if giornata:
            if aggiorna_se_esiste and descrizione is not None:
                giornata.descrizione = descrizione
                db.commit()
                db.refresh(giornata)
        else:
            giornata = ProgettoGiornaliero(progetto_id=progetto_id, data=data, descrizione=descrizione)
            db.add(giornata)
            db.commit()
            db.refresh(giornata)

        # Inserisci lavori validi
        for v in valide:
            ProgettoGiornalieroService.aggiungi_lavoro_operaio(
                db,
                giornata_id=giornata.id,
                operaio_id=v["operaio_id"],
                ora_inizio=v["ora_inizio"],
                ora_fine=v["ora_fine"],
                mezzo=v.get("mezzo"),
                descrizione=v.get("descrizione"),
            )

        return giornata

    # --- Materiali su giornata ---
    @staticmethod
    def aggiungi_materiale_a_giornata(db: Session, giornata_id: int, materiale_id: int, quantita: int,
                                      assegna_anche_al_progetto: bool = True) -> MaterialeUtilizzato:
        """Aggiunge un materiale usato nella giornata (e opzionalmente lo collega anche al progetto)."""
        if quantita is None or quantita <= 0:
            raise ValueError("La quantità deve essere un intero positivo")
        g = db.query(ProgettoGiornaliero).filter(ProgettoGiornaliero.id == giornata_id).first()
        if not g:
            raise ValueError(f"Progetto giornaliero con ID {giornata_id} non trovato")
        # Blocco su progetto completato
        ProgettoGiornalieroService._verifica_non_completato(g.progetto)
        m = db.query(Materiale).filter(Materiale.id == materiale_id).first()
        if not m:
            raise ValueError(f"Materiale con ID {materiale_id} non trovato")
        mu = MaterialeUtilizzato(
            quantita=quantita,
            materiale_id=materiale_id,
            progetto_id=g.progetto_id if assegna_anche_al_progetto else None,
            giornata_id=giornata_id
        )
        db.add(mu)
        db.commit()
        db.refresh(mu)
        return mu

    @staticmethod
    def rimuovi_materiale_giornata(db: Session, materiale_usato_id: int) -> bool:
        mu = db.query(MaterialeUtilizzato).filter(MaterialeUtilizzato.id == materiale_usato_id).first()
        if not mu:
            raise ValueError(f"MaterialeUsato con ID {materiale_usato_id} non trovato")
        # Blocco su progetto completato
        ProgettoGiornalieroService._verifica_non_completato(mu.giornata.progetto if mu.giornata else None)
        db.delete(mu)
        db.commit()
        return True

    # --- Allegati: Bolle e Buoni ---
    @staticmethod
    def aggiungi_bolla(db: Session, giornata_id: int, path: str) -> Bolla:
        if not path:
            raise ValueError("Path bolla obbligatorio")
        g = db.query(ProgettoGiornaliero).filter(ProgettoGiornaliero.id == giornata_id).first()
        if not g:
            raise ValueError(f"Progetto giornaliero con ID {giornata_id} non trovato")
        # Blocco su progetto completato
        ProgettoGiornalieroService._verifica_non_completato(g.progetto)
        b = Bolla(path=path, giornata_id=giornata_id)
        db.add(b)
        db.commit()
        db.refresh(b)
        return b

    @staticmethod
    def aggiungi_buono(db: Session, giornata_id: int, path: str) -> Buono:
        if not path:
            raise ValueError("Path buono obbligatorio")
        g = db.query(ProgettoGiornaliero).filter(ProgettoGiornaliero.id == giornata_id).first()
        if not g:
            raise ValueError(f"Progetto giornaliero con ID {giornata_id} non trovato")
        # Blocco su progetto completato
        ProgettoGiornalieroService._verifica_non_completato(g.progetto)
        b = Buono(path=path, giornata_id=giornata_id)
        db.add(b)
        db.commit()
        db.refresh(b)
        return b

    @staticmethod
    def get_progetto_giornaliero(db: Session, giornata_id: int) -> Optional[ProgettoGiornaliero]:
        """Recupera un progetto giornaliero per ID"""
        return db.query(ProgettoGiornaliero).filter(ProgettoGiornaliero.id == giornata_id).first()

    @staticmethod
    def get_progetti_giornalieri_per_progetto(db: Session, progetto_id: int) -> List[ProgettoGiornaliero]:
        """Recupera tutti i progetti giornalieri di un progetto"""
        return db.query(ProgettoGiornaliero).filter(
            ProgettoGiornaliero.progetto_id == progetto_id
        ).order_by(ProgettoGiornaliero.data.desc()).all()

    @staticmethod
    def get_progetti_giornalieri_per_data(db: Session, data: date) -> List[ProgettoGiornaliero]:
        """Recupera tutti i progetti giornalieri per una specifica data"""
        return db.query(ProgettoGiornaliero).filter(
            ProgettoGiornaliero.data == data
        ).all()

    @staticmethod
    def get_lavori_operaio_per_data(db: Session, operaio_id: int, data: date) -> List[LavoroOperaio]:
        """Recupera tutti i lavori di un operaio in una specifica data"""
        return db.query(LavoroOperaio).join(ProgettoGiornaliero).filter(
            LavoroOperaio.operaio_id == operaio_id,
            ProgettoGiornaliero.data == data
        ).order_by(LavoroOperaio.ora_inizio).all()

    @staticmethod
    def get_disponibilita_operaio(db: Session, operaio_id: int, data: date) -> List[Tuple[str, str]]:
        """
        Restituisce gli slot orari in cui l'operaio è disponibile in una certa data.
        Assume giornata lavorativa 00:00-23:59

        Returns:
            Lista di tuple (ora_inizio, ora_fine) degli slot disponibili
        """
        lavori = ProgettoGiornalieroService.get_lavori_operaio_per_data(db, operaio_id, data)

        if not lavori:
            return [("00:00", "23:59")]

        # Converti in minuti e ordina
        intervalli_occupati = []
        for lavoro in lavori:
            if lavoro.ora_inizio and lavoro.ora_fine:
                inizio = ProgettoGiornalieroService.converti_ora_str_a_minuti(lavoro.ora_inizio)
                fine = ProgettoGiornalieroService.converti_ora_str_a_minuti(lavoro.ora_fine)
                intervalli_occupati.append((inizio, fine))

        intervalli_occupati.sort()

        # Trova slot disponibili
        slot_disponibili = []
        ultimo_fine = 0  # 00:00

        for inizio, fine in intervalli_occupati:
            if inizio > ultimo_fine:
                # C'è uno slot disponibile
                slot_disponibili.append((
                    f"{ultimo_fine // 60:02d}:{ultimo_fine % 60:02d}",
                    f"{inizio // 60:02d}:{inizio % 60:02d}"
                ))
            ultimo_fine = max(ultimo_fine, fine)

        # Aggiungi slot finale se c'è tempo rimanente
        if ultimo_fine < 1439:  # 23:59
            slot_disponibili.append((
                f"{ultimo_fine // 60:02d}:{ultimo_fine % 60:02d}",
                "23:59"
            ))

        return slot_disponibili if slot_disponibili else []

    @staticmethod
    def get_tot_ore_operaio_intervallo(db: Session, operaio_id: int, data_inizio: date, data_fine: date) -> float:
        """
        Calcola il totale delle ore lavorate da un operaio in un intervallo di date (inclusivo).
        Usa il campo LavoroOperaio.data impostato alla data della giornata.
        """
        if not data_inizio or not data_fine:
            raise ValueError("data_inizio e data_fine sono obbligatorie")
        if data_fine < data_inizio:
            raise ValueError("data_fine non può essere precedente a data_inizio")

        lavori = db.query(LavoroOperaio).filter(
            LavoroOperaio.operaio_id == operaio_id,
            LavoroOperaio.data >= data_inizio,
            LavoroOperaio.data <= data_fine
        ).all()

        return round(sum(l.ore_lavorate for l in lavori), 2)

    # --- Navigazione: progetti e giornate per operaio ---
    @staticmethod
    def get_progetti_per_operaio(db: Session, operaio_id: int) -> List[Progetto]:
        """Restituisce l'elenco dei progetti a cui l'operaio ha partecipato (almeno un lavoro)."""
        # Join LavoroOperaio -> ProgettoGiornaliero -> Progetto e deduplica
        progetti = (
            db.query(Progetto)
            .join(ProgettoGiornaliero, Progetto.id == ProgettoGiornaliero.progetto_id)
            .join(LavoroOperaio, LavoroOperaio.giornata_id == ProgettoGiornaliero.id)
            .filter(LavoroOperaio.operaio_id == operaio_id)
            .distinct()
            .all()
        )
        return progetti

    @staticmethod
    def get_giornate_operaio_per_progetto(db: Session, operaio_id: int, progetto_id: int) -> List[ProgettoGiornaliero]:
        """Restituisce le giornate (distinte) in cui l'operaio ha lavorato su un progetto."""
        giornate = (
            db.query(ProgettoGiornaliero)
            .join(LavoroOperaio, LavoroOperaio.giornata_id == ProgettoGiornaliero.id)
            .filter(
                LavoroOperaio.operaio_id == operaio_id,
                ProgettoGiornaliero.progetto_id == progetto_id,
            )
            .distinct()
            .order_by(ProgettoGiornaliero.data)
            .all()
        )
        return giornate

    @staticmethod
    def get_dettaglio_giornata(db: Session, giornata_id: int) -> ProgettoGiornaliero:
        """Ritorna la giornata con relazioni utili (lavori, materiali, allegati)."""
        g = db.query(ProgettoGiornaliero).filter(ProgettoGiornaliero.id == giornata_id).first()
        if not g:
            raise ValueError(f"Progetto giornaliero con ID {giornata_id} non trovato")
        # Le relazioni sono lazy; qui ritorniamo l'oggetto e saranno accessibili
        return g
