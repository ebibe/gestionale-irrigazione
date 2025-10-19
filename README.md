# Gestionale Irrigazione

Sistema gestionale per aziende di irrigazione con interfaccia testuale interattiva (CLI) e interfaccia web (Streamlit): gestisce Clienti, Operai, Materiali, Progetti, giornate di lavoro, materiali utilizzati e allegati (bolle/buoni). Persistenza su SQLite tramite SQLAlchemy.

## Requisiti
- Python 3.10 o superiore (consigliato 3.11+)
- Sistema testato su Windows (cmd.exe) e compatibile con altri OS
- Dipendenze in `requirements.txt`

## Installazione
1) Facoltativo ma consigliato: creare un ambiente virtuale
```bat
python -m venv .venv
.venv\Scripts\activate
```
2) Installare le dipendenze
```bat
pip install -r requirements.txt
```

## Avvio rapido

### Interfaccia CLI (Command Line)
```bat
python main.py
```
Verrà mostrato un menu principale a sezioni: Clienti, Operai, Materiali, Progetti.

### Interfaccia Web (Streamlit) 🆕
```bat
streamlit run streamlit_app.py
```
Si aprirà automaticamente il browser web con l'interfaccia grafica. Se non si apre automaticamente, naviga a `http://localhost:8501`

**Vantaggi dell'interfaccia Streamlit:**
- ✨ Interfaccia grafica moderna e intuitiva
- 📊 Dashboard con statistiche in tempo reale
- 🔍 Ricerca e filtri avanzati
- 📋 Visualizzazione tabellare dei dati
- ✏️ Form interattivi per inserimento e modifica
- 💾 Gestione completa di tutte le funzionalità del sistema

## Struttura del progetto (principale)
```
ProgettoIng/
├── main.py                     # Interfaccia CLI interattiva
├── streamlit_app.py            # Interfaccia Web Streamlit 🆕
├── gestionale.py               # Facade: unifica i servizi
├── gestionale_irrigazione.db   # Database SQLite
├── entity/
│   ├── database.py             # Sessione e init DB
│   └── models.py               # Modelli SQLAlchemy e relazioni
├── services/
│   ├── cliente_service.py
│   ├── operaio_service.py
│   ├── materiale_service.py
│   ├── progetto_service.py
│   └── progetto_giornaliero_service.py
└── README.md
```

## Modello Dati (alto livello)
- Cliente (id, nome, cognome, telefono, descrizione)
- Operaio (id, nome, cognome, telefono, note)
- Materiale (id, nome unico, prezzo_unitario, descrizione)
- Progetto (id, codice_univoco, nome, via, descrizione, data_inizio, data_fine, stato, codice fatturazione DF/FA, cliente_id)
- ProgettoGiornaliero (id, progetto_id, data, descrizione, lavori, materiali_usati, bolle, buoni)
- LavoroOperaio (id, giornata_id, operaio_id, ora_inizio, ora_fine, ore_lavorate, mezzo, descrizione) con controllo sovrapposizioni orarie
- MaterialeUsato (id, giornata_id, materiale_id, quantita) con opzione assegnazione anche al progetto
- Allegati: Bolla, Buono (id, giornata_id, path)

Relazioni principali:
- Un Progetto appartiene a un Cliente; un Cliente ha più Progetti.
- Un Progetto ha più Giornate; una Giornata ha più Lavori/Materiali/Allegati.
- Le ore lavorate sono calcolate automaticamente da ora_inizio/ora_fine.

## Funzionalità principali (CLI)
- Clienti: elenco/ricerca, aggiungi, modifica, elimina, controllo duplicati con conferma.
- Operai: elenco/ricerca, aggiungi, modifica, elimina, controllo duplicati con conferma.
- Materiali: elenco/ricerca, aggiungi, modifica, elimina, nome unico case-insensitive.
- Progetti: elenco/ricerca, creazione, modifica campi (nome, via, descrizione, date, stato, fatturazione DF/FA),
  dettaglio completo (giornate, lavori, materiali, allegati), eliminazione con conferma.
- Giornate di progetto: crea/apri per data, aggiungi lavori con prevenzione sovrapposizioni orarie,
  aggiungi/rimuovi materiali usati, aggiungi bolle/buoni, elimina giornata (cascata su dati collegati).

### Nuova: Gestione Progetto con doppia ricerca (cliente → progetto)
Un’unica voce di menu che guida la gestione del progetto:
1) Cerca e seleziona il Cliente (per nome/cognome o elenco completo).
2) Visualizza i Progetti associati a quel cliente (con filtro per nome/codice/via/descrizione).
3) Seleziona il Progetto (per ID) e scegli l’azione:
   - Visualizza dettagli completi
   - Modifica (stesse opzioni della modifica classica, invariata)
   - Elimina (con conferma)

Questa funzione riusa la logica esistente senza alterare il comportamento di modifica.

## Navigazione nel menu
- Clienti → elenco/ricerca, aggiungi, modifica, elimina
- Operai → elenco/ricerca, aggiungi, modifica, elimina
- Materiali → elenco/ricerca, aggiungi, modifica, elimina
- Progetti →
  - Elenco/Ricerca progetti (tutti)
  - Crea progetto
  - Gestisci progetto (ricerca guidata cliente→progetto)
  - Modifica progetto (per ID)
  - Dettaglio progetto (per ID)
  - Elimina progetto (per ID)

## Casi d’uso tipici
1) Creazione progetto per un nuovo cliente
   - Clienti → Aggiungi cliente
   - Progetti → Crea progetto (seleziona cliente, compila campi)

2) Gestione progetto con doppia ricerca
   - Progetti → Gestisci progetto (cliente→progetto)
   - Filtra progetti del cliente per nome/codice/via/descrizione
   - Visualizza dettagli / Modifica / Elimina

3) Pianificazione giornata e lavori
   - Progetti → Modifica progetto → GESTISCI GIORNATE → Crea/Apri per data
   - Aggiungi lavoro operaio (con orari): il sistema blocca sovrapposizioni

4) Materiali su una giornata
   - Progetti → Modifica progetto → GESTISCI GIORNATE → Aggiungi materiale
   - Opzione per assegnare anche al progetto complessivo

5) Fatturazione di progetto
   - Progetti → Modifica progetto → Fatturazione: DF (da fatturare) o FA (fatturato, tipicamente quando completato)

## Interfaccia Streamlit 🆕

L'interfaccia web Streamlit offre un'esperienza utente moderna e intuitiva con le seguenti sezioni:

### 🏠 Home
- Dashboard con statistiche in tempo reale
- Metriche rapide (clienti, operai, materiali, progetti)
- Visualizzazione progetti recenti
- Guida introduttiva al sistema

### 👥 Gestione Clienti
- **Elenco Clienti**: Visualizzazione tabellare con ricerca
- **Aggiungi Cliente**: Form interattivo con validazione
- **Modifica Cliente**: Selezione e modifica dati esistenti
- **Elimina Cliente**: Eliminazione con conferma

### 👷 Gestione Operai
- **Elenco Operai**: Lista completa con conteggio lavori
- **Aggiungi Operaio**: Inserimento nuovi operai
- **Modifica Operaio**: Aggiornamento dati
- **Elimina Operaio**: Rimozione con conferma

### 📦 Gestione Materiali
- **Elenco Materiali**: Catalogo con prezzi
- **Aggiungi Materiale**: Creazione nuovi materiali
- **Modifica Materiale**: Aggiornamento prezzi e descrizioni
- **Elimina Materiale**: Rimozione materiali

### 📋 Gestione Progetti
- **Elenco Progetti**: Vista completa con filtri per stato
- **Nuovo Progetto**: Creazione progetto con associazione cliente
- **Modifica Progetto**: Aggiornamento dettagli, date, stato fatturazione
- **Dettaglio Progetto**: Vista completa con materiali e giornate
- **Elimina Progetto**: Rimozione con dati associati

### 📅 Gestione Giornate di Lavoro
- **Elenco Giornate**: Visualizzazione per progetto
- **Nuova Giornata**: Creazione giornata di lavoro
- **Aggiungi Lavoro**: Registrazione ore operai con controllo sovrapposizioni
- **Aggiungi Materiale**: Assegnazione materiali a giornata
- **Dettaglio Giornata**: Vista completa con totali ore e costi

### Screenshots

#### Home Page
![Home Page](https://github.com/user-attachments/assets/45ac9312-7b3b-4493-8ae0-3b5b47162e85)

#### Gestione Clienti
![Gestione Clienti](https://github.com/user-attachments/assets/19f0fb13-56a6-4123-8065-356165a85a95)

#### Gestione Progetti
![Gestione Progetti](https://github.com/user-attachments/assets/46ec7d2d-4447-40ba-ae10-e2ea58c0ee6c)

## Note e vincoli
- Nomi/cognomi/materiali normalizzati in MAIUSCOLO per ricerche e duplicati.
- Materiali: nome unico (case-insensitive).
- Operai: le fasce orarie nella stessa data non possono sovrapporsi (per lo stesso operaio).
- Il prezzo finale del progetto deriva dai materiali assegnati (somma quantità × prezzo unitario).
- Tutte le eliminazioni chiedono conferma e, dove indicato, rimuovono anche i dati collegati.

## Backup e database
- Il database è il file `gestionale_irrigazione.db` nella root del progetto.
- Eseguire copie di backup periodiche del file se necessario.

## Risoluzione problemi
- “Modulo non trovato”: verificare l’attivazione del venv e `pip install -r requirements.txt`.
- Problemi di caratteri su Windows: usare terminale con codifica UTF-8 oppure ignorare le emoji.
- Errori su formati data/ora: inserire nel formato richiesto (YYYY-MM-DD, HH:MM).

## Licenza
Uso interno didattico/dimostrativo. Adattare secondo necessità.
