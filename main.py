"""
MAIN - Gestionale Irrigazione
Interfaccia interattiva per gestire Clienti, Operai, Materiali e Progetti
"""
import os
from entity.database import SessionLocal, safe_init_db
from gestionale import Gestionale
from services.cliente_service import DuplicateWarning as ClienteDuplicateWarning
from services.operaio_service import DuplicateWarning as OperaioDuplicateWarning
from services.progetto_service import ProgettoDuplicatoWarning
from services.progetto_giornaliero_service import OrarioSovrappostoException
from datetime import datetime

# Stub forward declarations per il checker statico (le definizioni reali sono più sotto)

def dettaglio_progetto_menu(gestionale, progetto_id: int | None = None):
    """Mostra dettaglio completo di un progetto con tutte le informazioni.
    Se progetto_id è fornito, apre direttamente quel progetto.
    """
    print("\n🔎 DETTAGLIO PROGETTO")
    print("-" * 70)
    if progetto_id is None:
        lista_progetti(gestionale)
        pid = input("\nID progetto da visualizzare (0 per annullare): ").strip()
        if not pid or pid == '0':
            return
        try:
            progetto_id = int(pid)
        except ValueError:
            print("❌ ID non valido!")
            return
    try:
        progetto = gestionale.get_progetto(progetto_id)
        if not progetto:
            print(f"❌ Progetto con ID {progetto_id} non trovato!")
            return

        # Informazioni base progetto
        print(f"\n{'='*70}")
        print(f"📋 PROGETTO: {progetto.nome}")
        print(f"{'='*70}")
        print(f"🆔 ID: {progetto.id}")
        print(f"📟 Codice Univoco: {progetto.codice_univoco}")
        print(f"👤 Cliente: {progetto.cliente.nome} {progetto.cliente.cognome} (ID: {progetto.cliente_id})")
        if progetto.cliente.telefono:
            print(f"   📞 Tel: {progetto.cliente.telefono}")
        print(f"📍 Via/Indirizzo: {progetto.via or 'Non specificata'}")
        print(f"📝 Descrizione: {progetto.descrizione or 'Non specificata'}")
        print(f"📅 Data inizio: {progetto.data_inizio or 'Non definita'}")
        print(f"📅 Data fine: {progetto.data_fine or 'Non definita'}")
        print(f"🚦 Stato: {progetto.stato}")
        print(f"💰 Fatturazione: {progetto.codice or 'Non definita'}")

        # Giornate di lavoro
        print(f"\n{'-'*70}")
        print("📅 GIORNATE DI LAVORO:")
        print(f"{'-'*70}")
        giornate = gestionale.get_progetti_giornalieri_per_progetto(progetto_id)
        if not giornate:
            print("  ➜ Nessuna giornata registrata")
        else:
            ore_totali = 0
            print(f"  Totale giornate: {len(giornate)}\n")
            for g in giornate:
                ore_giornata = g.get_tot_ore()
                ore_totali += ore_giornata
                print(f"  📆 {g.data} (ID: G{g.id})")
                print(f"     👷 Operai: {g.get_num_operai()} | ⏱️  Ore lavorate: {ore_giornata}h")
                if g.descrizione:
                    print(f"     📝 Desc: {g.descrizione}")

                # Dettaglio lavori della giornata
                if g.lavori:
                    for lav in g.lavori:
                        print(f"        • {lav.operaio.nome} {lav.operaio.cognome}: {lav.ora_inizio}-{lav.ora_fine} ({lav.ore_lavorate}h)")
                        if lav.mezzo:
                            print(f"          Mezzo: {lav.mezzo}")

                # Materiali usati nella giornata
                if g.materiali_usati:
                    print(f"     📦 Materiali:")
                    for mu in g.materiali_usati:
                        print(f"        • {mu.materiale.nome} x{mu.quantita} (€{mu.materiale.prezzo_unitario}/u)")

                # Allegati
                num_bolle = len(g.bolle) if g.bolle else 0
                num_buoni = len(g.buoni) if g.buoni else 0
                if num_bolle > 0 or num_buoni > 0:
                    print(f"     📎 Allegati: {num_bolle} bolle, {num_buoni} buoni")
                print()

            print(f"  ⏱️  ORE TOTALI PROGETTO: {ore_totali}h")

        # Materiali totali del progetto
        print(f"\n{'-'*70}")
        print("📦 MATERIALI UTILIZZATI NEL PROGETTO:")
        print(f"{'-'*70}")
        # Usa la relazione corretta 'materiali_usati'
        if not progetto.materiali_usati or len(progetto.materiali_usati) == 0:
            print("  ➜ Nessun materiale assegnato al progetto")
        else:
            costo_materiali_totale = 0
            for pm in progetto.materiali_usati:
                costo_materiale = pm.materiale.prezzo_unitario * pm.quantita
                costo_materiali_totale += costo_materiale
                print(f"  • {pm.materiale.nome}")
                print(f"    Quantità: {pm.quantita} | Prezzo unitario: €{pm.materiale.prezzo_unitario}")
                print(f"    Subtotale: €{costo_materiale:.2f}")
            print(f"\n  💰 COSTO TOTALE MATERIALI: €{costo_materiali_totale:.2f}")

        # Calcolo prezzo finale
        print(f"\n{'-'*70}")
        print("💵 CALCOLO PREZZO FINALE:")
        print(f"{'-'*70}")
        try:
            prezzo_finale = gestionale.calcola_prezzo_progetto(progetto_id)
            print(f"  💰 PREZZO FINALE: €{prezzo_finale:.2f}")
        except Exception as e:
            print(f"  ⚠️  Errore nel calcolo: {str(e)}")

        print(f"{'='*70}\n")

    except ValueError:
        print("❌ ID non valido!")
    except Exception as e:
        print(f"❌ Errore: {str(e)}")

# Stub forward declarations per il checker statico (le definizioni reali sono più sotto)

def modifica_progetto(gestionale, progetto_id: int | None = None):
    print("\n✏️ MODIFICA PROGETTO")
    print("-" * 70)
    # Lista progetti
    if progetto_id is None:
        lista_progetti(gestionale)
        pid = input("\nID progetto da modificare (0 per annullare): ").strip()
        if not pid or pid == '0':
            return
        try:
            progetto_id = int(pid)
        except ValueError:
            print("❌ ID non valido!")
            return
    try:
        progetto = gestionale.get_progetto(progetto_id)
        if not progetto:
            print(f"❌ Progetto con ID {progetto_id} non trovato!")
            return
    except ValueError:
        print("❌ ID non valido!")
        return

    def _menu_modifica_progetto():
        print("\n🛠️  AZIONI MODIFICA PROGETTO:")
        print("  1. Modifica campi progetto (nome, via, descrizione, date, stato, fatturazione)")
        print("  2. Modifica giornata per data (descrizione/lavori/bolle/buoni/elimina)")
        print("  0. Torna indietro")

    def _modifica_campi_progetto():
        while True:
            # Ricarica stato corrente del progetto
            nonlocal progetto
            progetto = gestionale.get_progetto(progetto.id)
            print(f"\n📝 Modifica dati progetto: {progetto.nome} (ID {progetto.id})")
            print("Valori attuali:")
            print(f"  • Via: {progetto.via or 'N/A'}")
            print(f"  • Descrizione: {progetto.descrizione or 'N/A'}")
            print(f"  • Data inizio: {progetto.data_inizio or 'N/D'}")
            print(f"  • Data fine: {progetto.data_fine or 'N/D'}")
            print(f"  • Stato: {progetto.stato}")
            print(f"  • Fatturazione: {progetto.codice or 'N/A'}")
            if progetto.stato == 'completato':
                print("  (Nota: progetto completato → modificabili solo nome, descrizione, date e fatturazione)")

            print("\nScegli cosa modificare:")
            print("  1. Nome")
            print("  2. Via")
            print("  3. Descrizione")
            print("  4. Data inizio")
            print("  5. Data fine")
            print("  6. Stato (in_corso, completato, sospeso, annullato)")
            print("  7. Fatturazione (DF/FA)")
            print("  0. Torna indietro")
            scelta = input("Scelta: ").strip()
            if scelta == '0':
                break
            try:
                if scelta == '1':
                    nuovo = input("Nuovo nome: ").strip()
                    if nuovo:
                        gestionale.modifica_progetto(progetto.id, nome=nuovo)
                        print("✅ Nome aggiornato")
                elif scelta == '2':
                    nuovo = input("Nuova via: ").strip()
                    if nuovo:
                        gestionale.modifica_progetto(progetto.id, via=nuovo)
                        print("✅ Via aggiornata")
                elif scelta == '3':
                    nuovo = input("Nuova descrizione: ").strip()
                    if nuovo:
                        gestionale.modifica_progetto(progetto.id, descrizione=nuovo)
                        print("✅ Descrizione aggiornata")
                elif scelta == '4':
                    di = input("Nuova data inizio (AAAA-MM-GG): ").strip()
                    if di:
                        try:
                            data_pars = datetime.strptime(di, "%Y-%m-%d").date()
                            gestionale.modifica_progetto(progetto.id, data_inizio=data_pars)
                            print("✅ Data inizio aggiornata")
                        except ValueError:
                            print("❌ Data inizio non valida")
                elif scelta == '5':
                    df = input("Nuova data fine (AAAA-MM-GG): ").strip()
                    if df:
                        try:
                            data_pars = datetime.strptime(df, "%Y-%m-%d").date()
                            gestionale.modifica_progetto(progetto.id, data_fine=data_pars)
                            print("✅ Data fine aggiornata")
                        except ValueError:
                            print("❌ Data fine non valida")
                elif scelta == '6':
                    nuovo = input("Nuovo stato (in_corso, completato, sospeso, annullato): ").strip()
                    if nuovo:
                        gestionale.modifica_progetto(progetto.id, stato=nuovo)
                        print("✅ Stato aggiornato")
                elif scelta == '7':
                    nuovo = input("Fatturazione (DF = Da Fatturare, FA = Fatturato - solo se completato): ").strip().upper()
                    if nuovo in ('DF', 'FA'):
                        gestionale.modifica_progetto(progetto.id, codice=nuovo)
                        print("✅ Fatturazione aggiornata")
                    else:
                        print("❌ Codice non valido: usa DF o FA")
                else:
                    print("❌ Opzione non valida!")
            except Exception as e:
                print(f"❌ Errore: {str(e)}")

    def _menu_giornata_per_data():
        print("\n🗓️  GESTISCI GIORNATE DEL PROGETTO")
        giornata = None
        while True:
            if not giornata:
                # Pre-selezione: scegli giornata esistente o crea/apri per data
                print("\nSelezione giornata:")
                print("  1. Seleziona da elenco giornate del progetto")
                print("  2. Crea/Apri giornata per data")
                print("  0. Torna indietro")
                scelta_sel = input("Scegli opzione: ").strip()
                if scelta_sel == '0':
                    return
                elif scelta_sel == '1':
                    try:
                        giornate = gestionale.get_progetti_giornalieri_per_progetto(progetto_id)
                        if not giornate:
                            print("❌ Nessuna giornata presente per questo progetto. Crea la prima giornata.")
                            continue
                        print(f"\n📅 Giornate del progetto '{progetto.nome}':")
                        for g in giornate:
                            print(f"  [G{g.id}] {g.data} | Operai: {g.get_num_operai()} | Ore: {g.get_tot_ore()}h | Desc: {g.descrizione or 'N/A'}")
                        gid = input("ID giornata (solo numero, 0 per annullare): ").strip()
                        if not gid or gid == '0':
                            continue
                        try:
                            g_id = int(gid)
                            g = gestionale.get_progetto_giornaliero(g_id)
                            if not g or g.progetto_id != progetto_id:
                                print("❌ Giornata non valida per questo progetto")
                                continue
                            giornata = g
                            print(f"\n✅ Giornata selezionata: {giornata.data} (ID {giornata.id})")
                        except ValueError:
                            print("❌ ID non valido!")
                            continue
                    except Exception as e:
                        print(f"❌ Errore: {str(e)}")
                        continue
                elif scelta_sel == '2':
                    data_str = input("Data (AAAA-MM-GG): ").strip()
                    if not data_str:
                        print("❌ Data obbligatoria")
                        continue
                    try:
                        data_sel = datetime.strptime(data_str, "%Y-%m-%d").date()
                    except ValueError:
                        print("❌ Data non valida!")
                        continue
                    try:
                        descr_init = input("Descrizione iniziale (opzionale, usata solo se la giornata viene creata): ").strip() or None
                        g, created = gestionale.get_or_create_progetto_giornaliero(progetto_id, data_sel, descr_init)
                        giornata = g
                        if created:
                            print(f"\n✅ Giornata creata per il {giornata.data} (ID {giornata.id})")
                        else:
                            print(f"\nℹ️  Giornata esistente trovata per il {giornata.data} (ID {giornata.id})")
                    except Exception as e:
                        print(f"❌ Errore: {str(e)}")
                        giornata = None
                        continue
                else:
                    print("❌ Opzione non valida!")
                    continue

            # Sotto-menu azioni sulla giornata selezionata
            print("\n📅 Azioni sulla giornata:")
            print("  1. Modifica descrizione giornata")
            print("  2. Aggiungi lavoro operaio")
            print("  3. Aggiungi Bolla")
            print("  4. Aggiungi Buono")
            print("  5. Dettaglio giornata")
            print("  6. Elimina questa giornata")
            print("  7. Cambia giornata (seleziona da elenco)")
            # Allinea le etichette con le azioni implementate
            print("  8. Aggiungi materiale utilizzato")
            print("  9. Rimuovi materiale utilizzato")
            print("  0. Torna indietro")
            scelta_g = input("Scegli opzione: ").strip()
            if scelta_g == '0':
                break
            elif scelta_g == '1':
                nuova_desc = input("Nuova descrizione: ").strip()
                if not nuova_desc:
                    print("⚠️  Nessuna modifica effettuata.")
                    continue
                try:
                    g = gestionale.aggiorna_progetto_giornaliero(giornata.id, descrizione=nuova_desc)
                    giornata = g
                    print(f"\n✅ Descrizione aggiornata per il {g.data}")
                except Exception as e:
                    print(f"❌ Errore: {str(e)}")
            elif scelta_g == '2':
                # Aggiungi lavoro operaio
                try:
                    print("\nOperai disponibili:")
                    lista_operai(gestionale)
                    oid = input("ID operaio: ").strip()
                    operaio_id = int(oid)
                    ora_inizio = input("Ora inizio (HH:MM): ").strip()
                    ora_fine = input("Ora fine (HH:MM): ").strip()
                    mezzo = input("Mezzo (opzionale): ").strip() or None
                    descr = input("Descrizione (opzionale): ").strip() or None
                    lavoro = gestionale.aggiungi_lavoro_operaio(giornata.id, operaio_id, ora_inizio, ora_fine, mezzo, descr)
                    print(f"\n✅ Lavoro aggiunto: {ora_inizio}-{ora_fine} | Ore: {lavoro.ore_lavorate}h")
                except ValueError:
                    print("❌ Dati non validi!")
                except OrarioSovrappostoException as e:
                    print("\n🚫 SOVRAPPOSIZIONE:")
                    print(e)
                except Exception as e:
                    print(f"❌ Errore: {str(e)}")
            elif scelta_g == '3':
                path = input("Percorso file Bolla: ").strip()
                if not path:
                    print("❌ Percorso obbligatorio")
                    continue
                if not os.path.exists(path):
                    print("⚠️  File non trovato sul disco, salvo comunque il percorso.")
                try:
                    b = gestionale.aggiungi_bolla_giornata(giornata.id, path)
                    print(f"\n✅ Bolla aggiunta (ID {b.id})")
                except Exception as e:
                    print(f"❌ Errore: {str(e)}")
            elif scelta_g == '4':
                path = input("Percorso file Buono: ").strip()
                if not path:
                    print("❌ Percorso obbligatorio")
                    continue
                if not os.path.exists(path):
                    print("⚠️  File non trovato sul disco, salvo comunque il percorso.")
                try:
                    b = gestionale.aggiungi_buono_giornata(giornata.id, path)
                    print(f"\n✅ Buono aggiunto (ID {b.id})")
                except Exception as e:
                    print(f"❌ Errore: {str(e)}")
            elif scelta_g == '5':
                try:
                    g = gestionale.get_dettaglio_giornata(giornata.id)
                    print(f"\n📅 Data: {g.data} | Progetto: {g.progetto.nome} (ID {g.progetto_id})")
                    print(f"📝 Descrizione: {g.descrizione or 'N/A'}")
                    print("\n👷 Lavori:")
                    if not g.lavori:
                        print("  - Nessun lavoro")
                    else:
                        for l in g.lavori:
                            op = l.operaio
                            print(f"  - [{l.id}] {op.nome} {op.cognome} | {l.ora_inizio}-{l.ora_fine} | {l.ore_lavorate}h | Mezzo: {l.mezzo or 'N/A'}")
                            if l.descrizione:
                                print(f"       Desc: {l.descrizione}")
                    print("\n📄 Bolle:")
                    if not g.bolle:
                        print("  - Nessuna")
                    else:
                        for b in g.bolle:
                            print(f"  - [{b.id}] {b.path}")
                    print("\n🧾 Buoni:")
                    if not g.buoni:
                        print("  - Nessuno")
                    else:
                        for b in g.buoni:
                            print(f"  - [{b.id}] {b.path}")
                except Exception as e:
                    print(f"❌ Errore: {str(e)}")
            elif scelta_g == '6':
                try:
                    print(f"\n⚠️  Conferma eliminazione giornata del {giornata.data} (ID G{giornata.id})")
                    print("   Verranno eliminati anche lavori, materiali e allegati associati.")
                    conferma = input("Sei sicuro? (s/n): ").strip().lower()
                    if conferma != 's':
                        print("Operazione annullata.")
                        continue
                    gestionale.elimina_progetto_giornaliero(giornata.id)
                    print("\n✅ Giornata eliminata con successo.")
                    giornata = None
                except Exception as e:
                    print(f"❌ Errore: {str(e)}")
            elif scelta_g == '7':
                # Cambia giornata: torna alla pre-selezione
                giornata = None
                continue
            elif scelta_g == '8':
                # Aggiungi materiale utilizzato
                try:
                    print("\nMateriali disponibili:")
                    lista_materiali(gestionale)
                    mid = input("ID materiale: ").strip()
                    if not mid:
                        continue
                    materiale_id = int(mid)
                    quantita_str = input("Quantità utilizzata: ").strip()
                    if not quantita_str:
                        print("❌ Quantità obbligatoria")
                        continue
                    quantita = int(quantita_str)
                    if quantita <= 0:
                        print("❌ La quantità deve essere maggiore di 0")
                        continue

                    assegna = input("Assegnare anche al progetto? (s/n, default=s): ").strip().lower()
                    assegna_al_progetto = assegna != 'n'

                    mu = gestionale.aggiungi_materiale_giornata(giornata.id, materiale_id, quantita, assegna_al_progetto)
                    print(f"\n✅ Materiale aggiunto alla giornata: {mu.materiale.nome} x{mu.quantita}")
                    if assegna_al_progetto:
                        print("   (Assegnato anche al progetto)")
                except ValueError:
                    print("❌ Dati non validi!")
                except Exception as e:
                    print(f"❌ Errore: {str(e)}")
            elif scelta_g == '9':
                # Rimuovi materiale utilizzato
                try:
                    materiali = gestionale.get_materiali_giornata(giornata.id)
                    if not materiali:
                        print("❌ Nessun materiale presente in questa giornata")
                        continue
                    print("\n📦 Materiali nella giornata:")
                    for mu in materiali:
                        print(f"  [MU{mu.id}] {mu.materiale.nome} x{mu.quantita} (€{mu.materiale.prezzo_unitario}/u)")

                    mu_id = input("\nID materiale usato da rimuovere (MU + numero, 0 per annullare): ").strip()
                    if not mu_id or mu_id == '0':
                        continue
                    # Rimuovi il prefisso "MU" se presente
                    if mu_id.upper().startswith('MU'):
                        mu_id = mu_id[2:]
                    materiale_usato_id = int(mu_id)

                    conferma = input("Sei sicuro di voler rimuovere questo materiale? (s/n): ").strip().lower()
                    if conferma == 's':
                        gestionale.rimuovi_materiale_giornata(materiale_usato_id)
                        print("✅ Materiale rimosso dalla giornata")
                except ValueError:
                    print("❌ ID non valido!")
                except Exception as e:
                    print(f"❌ Errore: {str(e)}")
            else:
                print("❌ Opzione non valida!")

    while True:
        _menu_modifica_progetto()
        scelta = input("Scegli opzione: ").strip()
        if scelta == '0':
            break
        elif scelta == '1':
            _modifica_campi_progetto()
        elif scelta == '2':
            _menu_giornata_per_data()
        else:
            print("❌ Opzione non valida!")


def elimina_progetto(gestionale, progetto_id: int | None = None):
    print("\n🗑️  ELIMINA PROGETTO")
    print("-" * 70)
    if progetto_id is None:
        lista_progetti(gestionale)
        pid = input("\nID progetto da eliminare (0 per annullare): ").strip()
        if not pid or pid == '0':
            return
        try:
            progetto_id = int(pid)
        except ValueError:
            print("❌ ID non valido!")
            return
    try:
        progetto = gestionale.get_progetto(progetto_id)
        if not progetto:
            print(f"❌ Progetto con ID {progetto_id} non trovato!")
            return
        print(f"\n⚠️  Stai per eliminare: {progetto.nome} - Cliente: {progetto.cliente.nome} {progetto.cliente.cognome}")
        conferma = input("Sei sicuro? (s/n): ").strip().lower()
        if conferma == 's':
            gestionale.elimina_progetto(progetto_id)
            print("✅ Progetto eliminato!")
    except ValueError:
        print("❌ ID non valido!")
    except Exception as e:
        print(f"❌ Errore: {str(e)}")


def ricerche(gestionale):
    pass

def statistiche(gestionale):
    pass


def elimina_cliente(gestionale):
    """Elimina un cliente"""
    print("\n🗑️  ELIMINA CLIENTE")
    print("-" * 70)

    cliente = seleziona_cliente_interattivo(gestionale)
    if not cliente:
        return

    print(f"\n⚠️  Stai per eliminare: {cliente.nome} {cliente.cognome}")
    conferma = input("Sei sicuro? (s/n): ").strip().lower()
    if conferma == 's':
        try:
            gestionale.elimina_cliente(cliente.id)
            print("✅ Cliente eliminato!")
        except Exception as e:
            print(f"❌ Errore: {str(e)}")


def aggiungi_cliente(gestionale):
    """Aggiunge un nuovo cliente"""
    print("\n➕ AGGIUNGI CLIENTE")
    print("-" * 70)

    nome = input("Nome (obbligatorio): ").strip()
    cognome = input("Cognome (obbligatorio): ").strip()
    telefono = input("Telefono (opzionale): ").strip() or None
    descrizione = input("Descrizione (opzionale): ").strip() or None

    if not nome or not cognome:
        print("❌ Errore: Nome e cognome sono obbligatori!")
        return

    # Mostra riepilogo e chiedi conferma
    print("\n📋 Riepilogo:")
    print(f"  Nome: {nome}")
    print(f"  Cognome: {cognome}")
    print(f"  Telefono: {telefono or 'Non specificato'}")
    print(f"  Descrizione: {descrizione or 'Non specificata'}")

    conferma = input("\nSei sicuro di voler salvare? (s/n): ").strip().lower()
    if conferma != 's':
        print("⚠️  Operazione annullata.")
        return

    try:
        cliente = gestionale.aggiungi_cliente(nome, cognome, telefono, descrizione)
        print(f"\n✅ Cliente creato: {cliente.nome} {cliente.cognome} (ID: {cliente.id})")
    except ClienteDuplicateWarning as e:
        print(f"\n⚠️  ATTENZIONE: {e.message}")
        risposta = input("Vuoi crearlo comunque? (s/n): ").strip().lower()
        if risposta == 's':
            cliente = gestionale.aggiungi_cliente(nome, cognome, telefono, descrizione, force=True)
            print(f"\n✅ Cliente creato: {cliente.nome} {cliente.cognome} (ID: {cliente.id})")
    except Exception as e:
        print(f"❌ Errore: {str(e)}")


def modifica_cliente(gestionale):
    """Modifica un cliente esistente"""
    print("\n✏️ MODIFICA CLIENTE")
    print("-" * 70)

    cliente = seleziona_cliente_interattivo(gestionale)
    if not cliente:
        return

    print(f"\n📝 Modifica cliente: {cliente.nome} {cliente.cognome}")
    print("   (Lascia vuoto per mantenere il valore attuale)")

    nome = input(f"Nuovo nome [{cliente.nome}]: ").strip()
    cognome = input(f"Nuovo cognome [{cliente.cognome}]: ").strip()
    telefono = input(f"Nuovo telefono [{cliente.telefono or 'N/A'}]: ").strip()
    descrizione = input(f"Nuova descrizione [{cliente.descrizione or 'N/A'}]: ").strip()

    # Prepara i parametri (solo quelli non vuoti)
    kwargs = {}
    if nome:
        kwargs['nome'] = nome
    if cognome:
        kwargs['cognome'] = cognome
    if telefono:
        kwargs['telefono'] = telefono
    if descrizione:
        kwargs['descrizione'] = descrizione

    if not kwargs:
        print("⚠️  Nessuna modifica effettuata.")
        return

    try:
        cliente_aggiornato = gestionale.modifica_cliente(cliente.id, **kwargs)
        print(f"\n✅ Cliente aggiornato: {cliente_aggiornato.nome} {cliente_aggiornato.cognome}")
    except ClienteDuplicateWarning as e:
        print(f"\n⚠️  ATTENZIONE: {e.message}")
        risposta = input("Vuoi modificarlo comunque? (s/n): ").strip().lower()
        if risposta == 's':
            kwargs['force'] = True
            cliente_aggiornato = gestionale.modifica_cliente(cliente.id, **kwargs)
            print(f"✅ Cliente aggiornato: {cliente_aggiornato.nome} {cliente_aggiornato.cognome}")
    except Exception as e:
        print(f"❌ Errore: {str(e)}")


def pulisci_schermo():
    """Pulisce lo schermo del terminale"""
    os.system('cls' if os.name == 'nt' else 'clear')


def stampa_intestazione():
    """Stampa l'intestazione del gestionale"""
    print("\n" + "=" * 70)
    print("  🌱 GESTIONALE IRRIGAZIONE 🌱")
    print("=" * 70)


# ==================== FUNZIONI HELPER PER SELEZIONE INTERATTIVA ====================

def seleziona_cliente_interattivo(gestionale):
    """
    Permette di selezionare un cliente tramite ricerca invece di ID.
    Ritorna il cliente selezionato o None se annullato.
    """
    print("\n🔍 RICERCA CLIENTE")
    print("Inserisci nome o cognome per cercare (o INVIO per vedere tutti):")
    query = input("Ricerca: ").strip()

    if query:
        clienti = gestionale.cerca_clienti(query)
    else:
        clienti = gestionale.cerca_clienti()

    if not clienti:
        print("❌ Nessun cliente trovato.")
        return None

    print(f"\n✅ Trovati {len(clienti)} clienti:")
    for i, c in enumerate(clienti, 1):
        print(f"  {i}. [{c.id}] {c.nome} {c.cognome}", end="")
        if getattr(c, 'telefono', None):
            print(f" - Tel: {c.telefono}", end="")
        print()

    while True:
        sel = input("Seleziona numero elenco o ID cliente (0 per annullare): ").strip()
        if not sel or sel == '0':
            return None
        try:
            n = int(sel)
            # Se il numero è tra 1..len(clienti), selezione per indice
            if 1 <= n <= len(clienti):
                return clienti[n - 1]
            # Altrimenti interpreto come ID
            cliente = gestionale.get_cliente(n)
            if cliente:
                return cliente
            print("❌ Cliente non trovato per quell'ID.")
        except ValueError:
            print("❌ Inserisci un numero valido.")


def seleziona_operaio_interattivo(gestionale):
    print("\n🔍 RICERCA OPERAIO")
    query = input("Nome/Cognome/Telefono (INVIO = tutti): ").strip()
    operai = gestionale.cerca_operai(query) if query else gestionale.cerca_operai()
    if not operai:
        print("❌ Nessun operaio trovato.")
        return None
    for i, o in enumerate(operai, 1):
        print(f"  {i}. [{o.id}] {o.nome} {o.cognome} - {o.telefono or 'N/A'}")
    while True:
        sel = input("Seleziona numero elenco o ID (0 per annullare): ").strip()
        if not sel or sel == '0':
            return None
        try:
            n = int(sel)
            if 1 <= n <= len(operai):
                return operai[n - 1]
            op = gestionale.get_operaio(n)
            if op:
                return op
            print("❌ Operaio non trovato.")
        except ValueError:
            print("❌ Inserisci un numero valido.")


def seleziona_materiale_interattivo(gestionale):
    print("\n🔍 RICERCA MATERIALE")
    query = input("Nome/Descrizione (INVIO = tutti): ").strip()
    materiali = gestionale.cerca_materiali(query) if query else gestionale.cerca_materiali()
    if not materiali:
        print("❌ Nessun materiale trovato.")
        return None
    for i, m in enumerate(materiali, 1):
        print(f"  {i}. [{m.id}] {m.nome} - €{m.prezzo_unitario} | {m.descrizione or 'N/A'}")
    while True:
        sel = input("Seleziona numero elenco o ID (0 per annullare): ").strip()
        if not sel or sel == '0':
            return None
        try:
            n = int(sel)
            if 1 <= n <= len(materiali):
                return materiali[n - 1]
            mat = gestionale.get_materiale(n)
            if mat:
                return mat
            print("❌ Materiale non trovato.")
        except ValueError:
            print("❌ Inserisci un numero valido.")


# ==================== LISTE ====================

def lista_clienti(gestionale, query: str | None = None):
    clienti = gestionale.cerca_clienti(query) if query else gestionale.cerca_clienti()
    if not clienti:
        print("(nessun cliente)")
        return []
    print("\n👤 CLIENTI:")
    for c in clienti:
        print(f"  [{c.id}] {c.nome} {c.cognome} - {c.telefono or 'N/A'}")
    return clienti


def lista_operai(gestionale, query: str | None = None):
    operai = gestionale.cerca_operai(query) if query else gestionale.cerca_operai()
    if not operai:
        print("(nessun operaio)")
        return []
    print("\n👷 OPERAI:")
    for o in operai:
        print(f"  [{o.id}] {o.nome} {o.cognome} - {o.telefono or 'N/A'}")
    return operai


def lista_materiali(gestionale, query: str | None = None):
    materiali = gestionale.cerca_materiali(query) if query else gestionale.cerca_materiali()
    if not materiali:
        print("(nessun materiale)")
        return []
    print("\n📦 MATERIALI:")
    for m in materiali:
        print(f"  [{m.id}] {m.nome} - €{m.prezzo_unitario} | {m.descrizione or 'N/A'}")
    return materiali


def lista_progetti(gestionale, query: str | None = None, cliente_id: int | None = None):
    if cliente_id is not None:
        progetti = gestionale.get_progetti_cliente(cliente_id)
        # Se è fornita una query, filtra localmente per nome/codice/via/descrizione
        if query:
            q = query.strip().upper()
            progetti = [p for p in progetti if q in (p.nome or '').upper() or q in (p.codice_univoco or '').upper() or q in (p.via or '').upper() or q in (p.descrizione or '').upper()]
    else:
        progetti = gestionale.cerca_progetti(query) if query else gestionale.cerca_progetti()
    if not progetti:
        print("(nessun progetto)")
        return []
    print("\n📁 PROGETTI:")
    for p in progetti:
        print(f"  [{p.id}] {p.nome} | Cliente: {p.cliente.nome} {p.cliente.cognome} | Stato: {p.stato} | Cod: {p.codice or '-'}")
    return progetti


# ==================== CRUD INTERATTIVI OPERAIO/MATERIALE/PROGETTO ====================

def aggiungi_operaio_interattivo(gestionale):
    print("\n➕ AGGIUNGI OPERAIO")
    print("-" * 70)
    nome = input("Nome (obbligatorio): ").strip()
    cognome = input("Cognome (obbligatorio): ").strip()
    telefono = input("Telefono (opzionale): ").strip() or None
    note = input("Note (opzionale): ").strip() or None
    if not nome or not cognome:
        print("❌ Nome e cognome sono obbligatori")
        return
    try:
        op = gestionale.aggiungi_operaio(nome, cognome, telefono, note)
        print(f"✅ Operaio creato: {op.nome} {op.cognome} (ID {op.id})")
    except OperaioDuplicateWarning as e:
        print(f"⚠️  {e}")
        conferma = input("Creare comunque? (s/n): ").strip().lower()
        if conferma == 's':
            op = gestionale.aggiungi_operaio(nome, cognome, telefono, note, force=True)
            print(f"✅ Operaio creato: {op.nome} {op.cognome} (ID {op.id})")
    except Exception as e:
        print(f"❌ Errore: {str(e)}")


def modifica_operaio_interattivo(gestionale):
    print("\n✏️ MODIFICA OPERAIO")
    print("-" * 70)
    operaio = seleziona_operaio_interattivo(gestionale)
    if not operaio:
        return
    nome = input(f"Nuovo nome [{operaio.nome}]: ").strip()
    cognome = input(f"Nuovo cognome [{operaio.cognome}]: ").strip()
    telefono = input(f"Nuovo telefono [{operaio.telefono or 'N/A'}]: ").strip()
    note = input(f"Nuove note [{getattr(operaio, 'note', None) or 'N/A'}]: ").strip()
    kwargs = {}
    if nome:
        kwargs['nome'] = nome
    if cognome:
        kwargs['cognome'] = cognome
    if telefono:
        kwargs['telefono'] = telefono
    if note:
        kwargs['note'] = note
    if not kwargs:
        print("⚠️  Nessuna modifica")
        return
    try:
        op = gestionale.modifica_operaio(operaio.id, **kwargs)
        print(f"✅ Aggiornato: {op.nome} {op.cognome}")
    except OperaioDuplicateWarning as e:
        print(f"⚠️  {e}")
        conferma = input("Aggiornare comunque? (s/n): ").strip().lower()
        if conferma == 's':
            kwargs['force'] = True
            op = gestionale.modifica_operaio(operaio.id, **kwargs)
            print(f"✅ Aggiornato: {op.nome} {op.cognome}")
    except Exception as e:
        print(f"❌ Errore: {str(e)}")


def elimina_operaio_interattivo(gestionale):
    print("\n🗑️  ELIMINA OPERAIO")
    print("-" * 70)
    operaio = seleziona_operaio_interattivo(gestionale)
    if not operaio:
        return
    conferma = input(f"Eliminare {operaio.nome} {operaio.cognome}? (s/n): ").strip().lower()
    if conferma == 's':
        try:
            gestionale.elimina_operaio(operaio.id)
            print("✅ Operaio eliminato")
        except Exception as e:
            print(f"❌ Errore: {str(e)}")


def aggiungi_materiale_interattivo(gestionale):
    print("\n➕ AGGIUNGI MATERIALE")
    print("-" * 70)
    nome = input("Nome (unico): ").strip()
    prezzo = input("Prezzo unitario (€): ").strip()
    descr = input("Descrizione (opzionale): ").strip() or None
    if not nome:
        print("❌ Nome obbligatorio")
        return
    try:
        prezzo_val = float(prezzo) if prezzo else 0.0
    except ValueError:
        print("❌ Prezzo non valido")
        return
    try:
        m = gestionale.aggiungi_materiale(nome, prezzo_val, descr)
        print(f"✅ Materiale creato: {m.nome} (ID {m.id})")
    except Exception as e:
        print(f"❌ Errore: {str(e)}")


def modifica_materiale_interattivo(gestionale):
    print("\n✏️ MODIFICA MATERIALE")
    print("-" * 70)
    materiale = seleziona_materiale_interattivo(gestionale)
    if not materiale:
        return
    nome = input(f"Nuovo nome [{materiale.nome}]: ").strip()
    prezzo = input(f"Nuovo prezzo [{materiale.prezzo_unitario}]: ").strip()
    descr = input(f"Nuova descrizione [{materiale.descrizione or 'N/A'}]: ").strip()
    kwargs = {}
    if nome:
        kwargs['nome'] = nome
    if prezzo:
        try:
            kwargs['prezzo_unitario'] = float(prezzo)
        except ValueError:
            print("❌ Prezzo non valido")
            return
    if descr:
        kwargs['descrizione'] = descr
    if not kwargs:
        print("⚠️  Nessuna modifica")
        return
    try:
        m = gestionale.modifica_materiale(materiale.id, **kwargs)
        print(f"✅ Aggiornato: {m.nome}")
    except Exception as e:
        print(f"❌ Errore: {str(e)}")


def elimina_materiale_interattivo(gestionale):
    print("\n🗑️  ELIMINA MATERIALE")
    print("-" * 70)
    materiale = seleziona_materiale_interattivo(gestionale)
    if not materiale:
        return
    conferma = input(f"Eliminare {materiale.nome}? (s/n): ").strip().lower()
    if conferma == 's':
        try:
            gestionale.elimina_materiale(materiale.id)
            print("✅ Materiale eliminato")
        except Exception as e:
            print(f"❌ Errore: {str(e)}")


def crea_progetto_interattivo(gestionale):
    print("\n➕ CREA PROGETTO")
    print("-" * 70)
    cliente = seleziona_cliente_interattivo(gestionale)
    if not cliente:
        return
    nome = input("Nome progetto (obbligatorio): ").strip()
    via = input("Via/Indirizzo (opzionale): ").strip() or None
    descr = input("Descrizione (opzionale): ").strip() or None
    di = input("Data inizio (AAAA-MM-GG, opzionale): ").strip()
    df = input("Data fine (AAAA-MM-GG, opzionale): ").strip()
    data_inizio = None
    data_fine = None
    try:
        if di:
            data_inizio = datetime.strptime(di, "%Y-%m-%d").date()
        if df:
            data_fine = datetime.strptime(df, "%Y-%m-%d").date()
    except ValueError:
        print("❌ Formato data non valido")
        return
    if not nome:
        print("❌ Nome progetto obbligatorio")
        return
    try:
        p = gestionale.aggiungi_progetto(nome, cliente.id, via, descr, data_inizio, data_fine)
        print(f"✅ Progetto creato: {p.nome} (ID {p.id}) per {cliente.nome} {cliente.cognome}")
    except ProgettoDuplicatoWarning as e:
        print(f"⚠️  {e}")
        conferma = input("Creare comunque (force)? (s/n): ").strip().lower()
        if conferma == 's':
            p = gestionale.aggiungi_progetto(nome, cliente.id, via, descr, data_inizio, data_fine, force_duplicato=True)
            print(f"✅ Progetto creato: {p.nome} (ID {p.id}) per {cliente.nome} {cliente.cognome}")
    except Exception as e:
        print(f"❌ Errore: {str(e)}")


# ==================== DOPPIA RICERCA: GESTIONE PROGETTO ====================

def gestisci_progetto_ricerca_guidata(gestionale):
    """Un'unica opzione per cercare cliente → filtrare progetti → azioni su progetto."""
    print("\n🧭 GESTISCI PROGETTO (ricerca cliente → progetto)")
    print("-" * 70)
    cliente = seleziona_cliente_interattivo(gestionale)
    if not cliente:
        return

    while True:
        print(f"\n📁 Progetti di {cliente.nome} {cliente.cognome}:")
        filtro = input("Filtro (nome/codice/via/desc) o INVIO per tutti: ").strip()
        progetti = lista_progetti(gestionale, filtro or None, cliente_id=cliente.id)
        if not progetti:
            print("Nessun progetto per questo cliente.")
            return
        sel = input("\nSeleziona ID progetto (o 'c' per cambiare cliente, 0 per uscire): ").strip().lower()
        if not sel or sel == '0':
            return
        if sel == 'c':
            cliente = seleziona_cliente_interattivo(gestionale)
            if not cliente:
                return
            continue
        try:
            progetto_id = int(sel)
        except ValueError:
            print("❌ Inserisci un ID numerico valido.")
            continue
        progetto = gestionale.get_progetto(progetto_id)
        if not progetto or progetto.cliente_id != cliente.id:
            print("❌ Progetto non valido per questo cliente.")
            continue

        # Azioni sul progetto selezionato
        while True:
            print("\nAzioni:")
            print("  1. Visualizza dettagli")
            print("  2. Modifica progetto")
            print("  3. Elimina progetto")
            print("  0. Indietro")
            az = input("Scelta: ").strip()
            if az == '0':
                break
            elif az == '1':
                dettaglio_progetto_menu(gestionale, progetto_id)
            elif az == '2':
                # Riutilizzo esatto della funzione di modifica esistente
                modifica_progetto(gestionale, progetto_id)
            elif az == '3':
                elimina_progetto(gestionale, progetto_id)
                # Dopo eliminazione usciamo al livello precedente per ricaricare lista
                break
            else:
                print("❌ Opzione non valida")


# ==================== MENU ====================

def menu_clienti(gestionale):
    while True:
        print("\n👤 Clienti - Azioni:")
        print("  1. Elenco/Ricerca clienti")
        print("  2. Aggiungi cliente")
        print("  3. Modifica cliente")
        print("  4. Elimina cliente")
        print("  0. Indietro")
        s = input("Scelta: ").strip()
        if s == '0':
            break
        elif s == '1':
            q = input("Filtro (INVIO = tutti): ").strip()
            lista_clienti(gestionale, q or None)
        elif s == '2':
            aggiungi_cliente(gestionale)
        elif s == '3':
            modifica_cliente(gestionale)
        elif s == '4':
            elimina_cliente(gestionale)
        else:
            print("❌ Opzione non valida")


def menu_operai(gestionale):
    while True:
        print("\n👷 Operai - Azioni:")
        print("  1. Elenco/Ricerca operai")
        print("  2. Aggiungi operaio")
        print("  3. Modifica operaio")
        print("  4. Elimina operaio")
        print("  0. Indietro")
        s = input("Scelta: ").strip()
        if s == '0':
            break
        elif s == '1':
            q = input("Filtro (INVIO = tutti): ").strip()
            lista_operai(gestionale, q or None)
        elif s == '2':
            aggiungi_operaio_interattivo(gestionale)
        elif s == '3':
            modifica_operaio_interattivo(gestionale)
        elif s == '4':
            elimina_operaio_interattivo(gestionale)
        else:
            print("❌ Opzione non valida")


def menu_materiali(gestionale):
    while True:
        print("\n📦 Materiali - Azioni:")
        print("  1. Elenco/Ricerca materiali")
        print("  2. Aggiungi materiale")
        print("  3. Modifica materiale")
        print("  4. Elimina materiale")
        print("  0. Indietro")
        s = input("Scelta: ").strip()
        if s == '0':
            break
        elif s == '1':
            q = input("Filtro (INVIO = tutti): ").strip()
            lista_materiali(gestionale, q or None)
        elif s == '2':
            aggiungi_materiale_interattivo(gestionale)
        elif s == '3':
            modifica_materiale_interattivo(gestionale)
        elif s == '4':
            elimina_materiale_interattivo(gestionale)
        else:
            print("❌ Opzione non valida")


def menu_progetti(gestionale):
    while True:
        print("\n📁 Progetti - Azioni:")
        print("  1. Elenco/Ricerca progetti (tutti)")
        print("  2. Crea progetto")
        print("  3. Gestisci progetto (ricerca guidata cliente→progetto)")
        print("  4. Modifica progetto (selezione per ID)")
        print("  5. Dettaglio progetto (selezione per ID)")
        print("  6. Elimina progetto (selezione per ID)")
        print("  0. Indietro")
        s = input("Scelta: ").strip()
        if s == '0':
            break
        elif s == '1':
            q = input("Filtro (INVIO = tutti): ").strip()
            lista_progetti(gestionale, q or None)
        elif s == '2':
            crea_progetto_interattivo(gestionale)
        elif s == '3':
            gestisci_progetto_ricerca_guidata(gestionale)
        elif s == '4':
            modifica_progetto(gestionale)
        elif s == '5':
            dettaglio_progetto_menu(gestionale)
        elif s == '6':
            elimina_progetto(gestionale)
        else:
            print("❌ Opzione non valida")


def menu_principale(gestionale):
    while True:
        pulisci_schermo()
        stampa_intestazione()
        print("\nSeleziona una sezione:")
        print("  1. Clienti")
        print("  2. Operai")
        print("  3. Materiali")
        print("  4. Progetti")
        print("  0. Esci")
        scelta = input("Scelta: ").strip()
        if scelta == '0':
            break
        elif scelta == '1':
            menu_clienti(gestionale)
        elif scelta == '2':
            menu_operai(gestionale)
        elif scelta == '3':
            menu_materiali(gestionale)
        elif scelta == '4':
            menu_progetti(gestionale)
        else:
            print("❌ Opzione non valida")


def main():
    # Inizializza DB e sessione
    safe_init_db()
    db = SessionLocal()
    try:
        gestionale = Gestionale(db)
        menu_principale(gestionale)
    finally:
        db.close()
        print("\n👋 Chiusura gestionale. A presto!")


if __name__ == "__main__":
    main()
