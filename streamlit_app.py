"""
Gestionale Irrigazione - Streamlit Frontend
Interfaccia web per la gestione completa del sistema di irrigazione
"""
import streamlit as st
from datetime import date, datetime
from entity.database import SessionLocal, safe_init_db
from gestionale import Gestionale
from services.cliente_service import DuplicateWarning as ClienteDuplicateWarning
from services.operaio_service import DuplicateWarning as OperaioDuplicateWarning
from services.progetto_service import ProgettoDuplicatoWarning
from services.progetto_giornaliero_service import OrarioSovrappostoException

# Configurazione pagina
st.set_page_config(
    page_title="Gestionale Irrigazione",
    page_icon="💧",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Inizializzazione database
safe_init_db()

# Inizializzazione session state
if 'db_session' not in st.session_state:
    st.session_state.db_session = SessionLocal()
    st.session_state.gestionale = Gestionale(st.session_state.db_session)

gestionale = st.session_state.gestionale

# CSS personalizzato
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #1f77b4;
        font-weight: bold;
        text-align: center;
        margin-bottom: 2rem;
    }
    .section-header {
        font-size: 1.8rem;
        color: #2c3e50;
        font-weight: bold;
        margin-top: 2rem;
        margin-bottom: 1rem;
    }
    .success-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #d4edda;
        border: 1px solid #c3e6cb;
        color: #155724;
    }
    .error-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #f8d7da;
        border: 1px solid #f5c6cb;
        color: #721c24;
    }
    .info-box {
        padding: 1rem;
        border-radius: 0.5rem;
        background-color: #d1ecf1;
        border: 1px solid #bee5eb;
        color: #0c5460;
    }
</style>
""", unsafe_allow_html=True)

# Sidebar per navigazione
st.sidebar.markdown("# 💧 Gestionale Irrigazione")
st.sidebar.markdown("---")

menu_options = {
    "🏠 Home": "home",
    "👥 Clienti": "clienti",
    "👷 Operai": "operai",
    "📦 Materiali": "materiali",
    "📋 Progetti": "progetti",
    "📅 Giornate di Lavoro": "giornate"
}

selected_menu = st.sidebar.radio("Menu", list(menu_options.keys()))
current_page = menu_options[selected_menu]

st.sidebar.markdown("---")
st.sidebar.markdown("### 📊 Statistiche Rapide")
try:
    total_clienti = len(gestionale.cerca_clienti())
    total_operai = len(gestionale.cerca_operai())
    total_materiali = len(gestionale.cerca_materiali())
    total_progetti = len(gestionale.cerca_progetti())
    
    st.sidebar.metric("Clienti", total_clienti)
    st.sidebar.metric("Operai", total_operai)
    st.sidebar.metric("Materiali", total_materiali)
    st.sidebar.metric("Progetti", total_progetti)
except Exception as e:
    st.sidebar.error(f"Errore nel caricamento statistiche: {str(e)}")

# ==================== HOME PAGE ====================
if current_page == "home":
    st.markdown('<div class="main-header">💧 Gestionale Irrigazione</div>', unsafe_allow_html=True)
    
    st.markdown("""
    ## Benvenuto nel Sistema di Gestione per Aziende di Irrigazione
    
    Questo gestionale ti permette di gestire in modo completo tutti gli aspetti della tua azienda:
    
    ### 📌 Funzionalità Principali
    
    - **👥 Clienti**: Gestisci l'anagrafica dei tuoi clienti
    - **👷 Operai**: Gestisci il personale e monitora le ore lavorate
    - **📦 Materiali**: Catalogo materiali con prezzi
    - **📋 Progetti**: Gestisci progetti, preventivi e fatturazione
    - **📅 Giornate di Lavoro**: Registra lavori giornalieri, materiali usati e allegati
    
    ### 🚀 Come Iniziare
    
    1. Inizia aggiungendo i tuoi **Clienti**
    2. Aggiungi gli **Operai** del tuo team
    3. Crea il catalogo **Materiali**
    4. Crea i **Progetti** associandoli ai clienti
    5. Registra le **Giornate di Lavoro** per ogni progetto
    
    **Seleziona una sezione dal menu a sinistra per iniziare!**
    """)
    
    # Dashboard con metriche in colonne
    st.markdown("### 📊 Dashboard")
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("👥 Clienti Totali", total_clienti, help="Numero totale di clienti registrati")
    with col2:
        st.metric("👷 Operai Totali", total_operai, help="Numero totale di operai nel team")
    with col3:
        st.metric("📦 Materiali", total_materiali, help="Numero di materiali nel catalogo")
    with col4:
        st.metric("📋 Progetti", total_progetti, help="Numero totale di progetti")
    
    # Progetti recenti
    st.markdown("### 📋 Progetti Recenti")
    progetti = gestionale.cerca_progetti()
    if progetti:
        progetti_df_data = []
        for p in progetti[-5:]:  # Ultimi 5 progetti
            progetti_df_data.append({
                "ID": p.id,
                "Nome": p.nome,
                "Cliente": f"{p.cliente.nome} {p.cliente.cognome}",
                "Stato": p.stato,
                "Data Inizio": p.data_inizio or "Non definita",
                "Codice Fatt.": p.codice or "N/A"
            })
        st.dataframe(progetti_df_data, use_container_width=True)
    else:
        st.info("Nessun progetto presente. Crea il tuo primo progetto!")

# ==================== CLIENTI ====================
elif current_page == "clienti":
    st.markdown('<div class="main-header">👥 Gestione Clienti</div>', unsafe_allow_html=True)
    
    tabs = st.tabs(["📋 Elenco Clienti", "➕ Aggiungi Cliente", "✏️ Modifica Cliente", "🗑️ Elimina Cliente"])
    
    # Tab 1: Elenco Clienti
    with tabs[0]:
        st.markdown("### 📋 Elenco Clienti")
        
        search_query = st.text_input("🔍 Cerca cliente (nome, cognome o telefono)", key="search_clienti")
        
        if search_query:
            clienti = gestionale.cerca_clienti(search_query)
        else:
            clienti = gestionale.cerca_clienti()
        
        if clienti:
            clienti_data = []
            for c in clienti:
                clienti_data.append({
                    "ID": c.id,
                    "Nome": c.nome,
                    "Cognome": c.cognome,
                    "Telefono": c.telefono or "N/A",
                    "Descrizione": c.descrizione or "N/A",
                    "N° Progetti": len(c.progetti)
                })
            st.dataframe(clienti_data, use_container_width=True)
            st.success(f"✅ Trovati {len(clienti)} clienti")
        else:
            st.warning("⚠️ Nessun cliente trovato")
    
    # Tab 2: Aggiungi Cliente
    with tabs[1]:
        st.markdown("### ➕ Aggiungi Nuovo Cliente")
        
        with st.form("add_cliente_form"):
            col1, col2 = st.columns(2)
            with col1:
                nome = st.text_input("Nome *", key="add_nome")
                telefono = st.text_input("Telefono", key="add_telefono")
            with col2:
                cognome = st.text_input("Cognome *", key="add_cognome")
                descrizione = st.text_area("Descrizione", key="add_descrizione")
            
            force = st.checkbox("Forza inserimento (ignora duplicati)", key="add_force")
            submit = st.form_submit_button("➕ Aggiungi Cliente")
            
            if submit:
                if not nome or not cognome:
                    st.error("❌ Nome e Cognome sono obbligatori!")
                else:
                    try:
                        cliente = gestionale.aggiungi_cliente(
                            nome=nome,
                            cognome=cognome,
                            telefono=telefono if telefono else None,
                            descrizione=descrizione if descrizione else None,
                            force=force
                        )
                        st.success(f"✅ Cliente '{cliente.nome} {cliente.cognome}' aggiunto con successo! (ID: {cliente.id})")
                        st.session_state.db_session.commit()
                    except ClienteDuplicateWarning as e:
                        st.warning(f"⚠️ {str(e)}\nSpunta 'Forza inserimento' per procedere comunque.")
                    except Exception as e:
                        st.error(f"❌ Errore: {str(e)}")
                        st.session_state.db_session.rollback()
    
    # Tab 3: Modifica Cliente
    with tabs[2]:
        st.markdown("### ✏️ Modifica Cliente")
        
        clienti_mod = gestionale.cerca_clienti()
        if clienti_mod:
            cliente_options = {f"{c.id} - {c.nome} {c.cognome}": c.id for c in clienti_mod}
            selected_cliente = st.selectbox("Seleziona Cliente", list(cliente_options.keys()))
            
            if selected_cliente:
                cliente_id = cliente_options[selected_cliente]
                cliente = gestionale.get_cliente(cliente_id)
                
                with st.form("mod_cliente_form"):
                    col1, col2 = st.columns(2)
                    with col1:
                        nome_mod = st.text_input("Nome", value=cliente.nome)
                        telefono_mod = st.text_input("Telefono", value=cliente.telefono or "")
                    with col2:
                        cognome_mod = st.text_input("Cognome", value=cliente.cognome)
                        descrizione_mod = st.text_area("Descrizione", value=cliente.descrizione or "")
                    
                    force_mod = st.checkbox("Forza modifica (ignora duplicati)")
                    submit_mod = st.form_submit_button("💾 Salva Modifiche")
                    
                    if submit_mod:
                        try:
                            gestionale.modifica_cliente(
                                cliente_id=cliente_id,
                                nome=nome_mod if nome_mod != cliente.nome else None,
                                cognome=cognome_mod if cognome_mod != cliente.cognome else None,
                                telefono=telefono_mod if telefono_mod != (cliente.telefono or "") else None,
                                descrizione=descrizione_mod if descrizione_mod != (cliente.descrizione or "") else None,
                                force=force_mod
                            )
                            st.success(f"✅ Cliente aggiornato con successo!")
                            st.session_state.db_session.commit()
                        except ClienteDuplicateWarning as e:
                            st.warning(f"⚠️ {str(e)}")
                        except Exception as e:
                            st.error(f"❌ Errore: {str(e)}")
                            st.session_state.db_session.rollback()
        else:
            st.info("ℹ️ Nessun cliente disponibile per la modifica")
    
    # Tab 4: Elimina Cliente
    with tabs[3]:
        st.markdown("### 🗑️ Elimina Cliente")
        st.warning("⚠️ L'eliminazione di un cliente eliminerà anche tutti i suoi progetti!")
        
        clienti_del = gestionale.cerca_clienti()
        if clienti_del:
            cliente_del_options = {f"{c.id} - {c.nome} {c.cognome} ({len(c.progetti)} progetti)": c.id for c in clienti_del}
            selected_cliente_del = st.selectbox("Seleziona Cliente da Eliminare", list(cliente_del_options.keys()))
            
            if selected_cliente_del:
                cliente_id_del = cliente_del_options[selected_cliente_del]
                cliente_to_del = gestionale.get_cliente(cliente_id_del)
                
                st.error(f"Stai per eliminare: {cliente_to_del.nome} {cliente_to_del.cognome}")
                st.warning(f"Verranno eliminati anche {len(cliente_to_del.progetti)} progetti associati!")
                
                if st.button("🗑️ CONFERMA ELIMINAZIONE", type="primary"):
                    try:
                        gestionale.elimina_cliente(cliente_id_del)
                        st.success("✅ Cliente eliminato con successo!")
                        st.session_state.db_session.commit()
                    except Exception as e:
                        st.error(f"❌ Errore: {str(e)}")
                        st.session_state.db_session.rollback()
        else:
            st.info("ℹ️ Nessun cliente disponibile")

# ==================== OPERAI ====================
elif current_page == "operai":
    st.markdown('<div class="main-header">👷 Gestione Operai</div>', unsafe_allow_html=True)
    
    tabs = st.tabs(["📋 Elenco Operai", "➕ Aggiungi Operaio", "✏️ Modifica Operaio", "🗑️ Elimina Operaio"])
    
    # Tab 1: Elenco Operai
    with tabs[0]:
        st.markdown("### 📋 Elenco Operai")
        
        search_query = st.text_input("🔍 Cerca operaio (nome, cognome o telefono)", key="search_operai")
        
        if search_query:
            operai = gestionale.cerca_operai(search_query)
        else:
            operai = gestionale.cerca_operai()
        
        if operai:
            operai_data = []
            for o in operai:
                operai_data.append({
                    "ID": o.id,
                    "Nome": o.nome,
                    "Cognome": o.cognome,
                    "Telefono": o.telefono or "N/A",
                    "Note": o.note or "N/A",
                    "N° Lavori": len(o.lavori)
                })
            st.dataframe(operai_data, use_container_width=True)
            st.success(f"✅ Trovati {len(operai)} operai")
        else:
            st.warning("⚠️ Nessun operaio trovato")
    
    # Tab 2: Aggiungi Operaio
    with tabs[1]:
        st.markdown("### ➕ Aggiungi Nuovo Operaio")
        
        with st.form("add_operaio_form"):
            col1, col2 = st.columns(2)
            with col1:
                nome = st.text_input("Nome *", key="add_op_nome")
                telefono = st.text_input("Telefono", key="add_op_telefono")
            with col2:
                cognome = st.text_input("Cognome *", key="add_op_cognome")
                note = st.text_area("Note", key="add_op_note")
            
            force = st.checkbox("Forza inserimento (ignora duplicati)", key="add_op_force")
            submit = st.form_submit_button("➕ Aggiungi Operaio")
            
            if submit:
                if not nome or not cognome:
                    st.error("❌ Nome e Cognome sono obbligatori!")
                else:
                    try:
                        operaio = gestionale.aggiungi_operaio(
                            nome=nome,
                            cognome=cognome,
                            telefono=telefono if telefono else None,
                            note=note if note else None,
                            force=force
                        )
                        st.success(f"✅ Operaio '{operaio.nome} {operaio.cognome}' aggiunto con successo! (ID: {operaio.id})")
                        st.session_state.db_session.commit()
                    except OperaioDuplicateWarning as e:
                        st.warning(f"⚠️ {str(e)}\nSpunta 'Forza inserimento' per procedere comunque.")
                    except Exception as e:
                        st.error(f"❌ Errore: {str(e)}")
                        st.session_state.db_session.rollback()
    
    # Tab 3: Modifica Operaio
    with tabs[2]:
        st.markdown("### ✏️ Modifica Operaio")
        
        operai_mod = gestionale.cerca_operai()
        if operai_mod:
            operaio_options = {f"{o.id} - {o.nome} {o.cognome}": o.id for o in operai_mod}
            selected_operaio = st.selectbox("Seleziona Operaio", list(operaio_options.keys()))
            
            if selected_operaio:
                operaio_id = operaio_options[selected_operaio]
                operaio = gestionale.get_operaio(operaio_id)
                
                with st.form("mod_operaio_form"):
                    col1, col2 = st.columns(2)
                    with col1:
                        nome_mod = st.text_input("Nome", value=operaio.nome)
                        telefono_mod = st.text_input("Telefono", value=operaio.telefono or "")
                    with col2:
                        cognome_mod = st.text_input("Cognome", value=operaio.cognome)
                        note_mod = st.text_area("Note", value=operaio.note or "")
                    
                    force_mod = st.checkbox("Forza modifica (ignora duplicati)")
                    submit_mod = st.form_submit_button("💾 Salva Modifiche")
                    
                    if submit_mod:
                        try:
                            gestionale.modifica_operaio(
                                operaio_id=operaio_id,
                                nome=nome_mod if nome_mod != operaio.nome else None,
                                cognome=cognome_mod if cognome_mod != operaio.cognome else None,
                                telefono=telefono_mod if telefono_mod != (operaio.telefono or "") else None,
                                note=note_mod if note_mod != (operaio.note or "") else None,
                                force=force_mod
                            )
                            st.success(f"✅ Operaio aggiornato con successo!")
                            st.session_state.db_session.commit()
                        except OperaioDuplicateWarning as e:
                            st.warning(f"⚠️ {str(e)}")
                        except Exception as e:
                            st.error(f"❌ Errore: {str(e)}")
                            st.session_state.db_session.rollback()
        else:
            st.info("ℹ️ Nessun operaio disponibile per la modifica")
    
    # Tab 4: Elimina Operaio
    with tabs[3]:
        st.markdown("### 🗑️ Elimina Operaio")
        
        operai_del = gestionale.cerca_operai()
        if operai_del:
            operaio_del_options = {f"{o.id} - {o.nome} {o.cognome}": o.id for o in operai_del}
            selected_operaio_del = st.selectbox("Seleziona Operaio da Eliminare", list(operaio_del_options.keys()))
            
            if selected_operaio_del:
                operaio_id_del = operaio_del_options[selected_operaio_del]
                operaio_to_del = gestionale.get_operaio(operaio_id_del)
                
                st.error(f"Stai per eliminare: {operaio_to_del.nome} {operaio_to_del.cognome}")
                
                if st.button("🗑️ CONFERMA ELIMINAZIONE", type="primary"):
                    try:
                        gestionale.elimina_operaio(operaio_id_del)
                        st.success("✅ Operaio eliminato con successo!")
                        st.session_state.db_session.commit()
                    except Exception as e:
                        st.error(f"❌ Errore: {str(e)}")
                        st.session_state.db_session.rollback()
        else:
            st.info("ℹ️ Nessun operaio disponibile")

# ==================== MATERIALI ====================
elif current_page == "materiali":
    st.markdown('<div class="main-header">📦 Gestione Materiali</div>', unsafe_allow_html=True)
    
    tabs = st.tabs(["📋 Elenco Materiali", "➕ Aggiungi Materiale", "✏️ Modifica Materiale", "🗑️ Elimina Materiale"])
    
    # Tab 1: Elenco Materiali
    with tabs[0]:
        st.markdown("### 📋 Elenco Materiali")
        
        search_query = st.text_input("🔍 Cerca materiale (nome o descrizione)", key="search_materiali")
        
        if search_query:
            materiali = gestionale.cerca_materiali(search_query)
        else:
            materiali = gestionale.cerca_materiali()
        
        if materiali:
            materiali_data = []
            for m in materiali:
                materiali_data.append({
                    "ID": m.id,
                    "Nome": m.nome,
                    "Prezzo Unitario (€)": f"{m.prezzo_unitario:.2f}",
                    "Descrizione": m.descrizione or "N/A"
                })
            st.dataframe(materiali_data, use_container_width=True)
            st.success(f"✅ Trovati {len(materiali)} materiali")
        else:
            st.warning("⚠️ Nessun materiale trovato")
    
    # Tab 2: Aggiungi Materiale
    with tabs[1]:
        st.markdown("### ➕ Aggiungi Nuovo Materiale")
        
        with st.form("add_materiale_form"):
            nome = st.text_input("Nome Materiale *", key="add_mat_nome")
            prezzo = st.number_input("Prezzo Unitario (€)", min_value=0.0, value=0.0, step=0.01, key="add_mat_prezzo")
            descrizione = st.text_area("Descrizione", key="add_mat_descrizione")
            
            submit = st.form_submit_button("➕ Aggiungi Materiale")
            
            if submit:
                if not nome:
                    st.error("❌ Nome materiale è obbligatorio!")
                else:
                    try:
                        materiale = gestionale.aggiungi_materiale(
                            nome=nome,
                            prezzo_unitario=prezzo,
                            descrizione=descrizione if descrizione else None
                        )
                        st.success(f"✅ Materiale '{materiale.nome}' aggiunto con successo! (ID: {materiale.id})")
                        st.session_state.db_session.commit()
                    except Exception as e:
                        st.error(f"❌ Errore: {str(e)}")
                        st.session_state.db_session.rollback()
    
    # Tab 3: Modifica Materiale
    with tabs[2]:
        st.markdown("### ✏️ Modifica Materiale")
        
        materiali_mod = gestionale.cerca_materiali()
        if materiali_mod:
            materiale_options = {f"{m.id} - {m.nome} (€{m.prezzo_unitario:.2f})": m.id for m in materiali_mod}
            selected_materiale = st.selectbox("Seleziona Materiale", list(materiale_options.keys()))
            
            if selected_materiale:
                materiale_id = materiale_options[selected_materiale]
                materiale = gestionale.get_materiale(materiale_id)
                
                with st.form("mod_materiale_form"):
                    nome_mod = st.text_input("Nome", value=materiale.nome)
                    prezzo_mod = st.number_input("Prezzo Unitario (€)", min_value=0.0, value=materiale.prezzo_unitario, step=0.01)
                    descrizione_mod = st.text_area("Descrizione", value=materiale.descrizione or "")
                    
                    submit_mod = st.form_submit_button("💾 Salva Modifiche")
                    
                    if submit_mod:
                        try:
                            gestionale.modifica_materiale(
                                materiale_id=materiale_id,
                                nome=nome_mod if nome_mod != materiale.nome else None,
                                prezzo_unitario=prezzo_mod if prezzo_mod != materiale.prezzo_unitario else None,
                                descrizione=descrizione_mod if descrizione_mod != (materiale.descrizione or "") else None
                            )
                            st.success(f"✅ Materiale aggiornato con successo!")
                            st.session_state.db_session.commit()
                        except Exception as e:
                            st.error(f"❌ Errore: {str(e)}")
                            st.session_state.db_session.rollback()
        else:
            st.info("ℹ️ Nessun materiale disponibile per la modifica")
    
    # Tab 4: Elimina Materiale
    with tabs[3]:
        st.markdown("### 🗑️ Elimina Materiale")
        
        materiali_del = gestionale.cerca_materiali()
        if materiali_del:
            materiale_del_options = {f"{m.id} - {m.nome}": m.id for m in materiali_del}
            selected_materiale_del = st.selectbox("Seleziona Materiale da Eliminare", list(materiale_del_options.keys()))
            
            if selected_materiale_del:
                materiale_id_del = materiale_del_options[selected_materiale_del]
                materiale_to_del = gestionale.get_materiale(materiale_id_del)
                
                st.error(f"Stai per eliminare: {materiale_to_del.nome}")
                
                if st.button("🗑️ CONFERMA ELIMINAZIONE", type="primary"):
                    try:
                        gestionale.elimina_materiale(materiale_id_del)
                        st.success("✅ Materiale eliminato con successo!")
                        st.session_state.db_session.commit()
                    except Exception as e:
                        st.error(f"❌ Errore: {str(e)}")
                        st.session_state.db_session.rollback()
        else:
            st.info("ℹ️ Nessun materiale disponibile")

# ==================== PROGETTI ====================
elif current_page == "progetti":
    st.markdown('<div class="main-header">📋 Gestione Progetti</div>', unsafe_allow_html=True)
    
    tabs = st.tabs(["📋 Elenco Progetti", "➕ Nuovo Progetto", "✏️ Modifica Progetto", "👁️ Dettaglio Progetto", "🗑️ Elimina Progetto"])
    
    # Tab 1: Elenco Progetti
    with tabs[0]:
        st.markdown("### 📋 Elenco Progetti")
        
        col1, col2 = st.columns([3, 1])
        with col1:
            search_query = st.text_input("🔍 Cerca progetto", key="search_progetti")
        with col2:
            stato_filter = st.selectbox("Filtra per Stato", ["Tutti", "in_corso", "completato", "sospeso", "annullato"])
        
        if search_query:
            progetti = gestionale.cerca_progetti(search_query)
        elif stato_filter != "Tutti":
            progetti = gestionale.get_progetti_per_stato(stato_filter)
        else:
            progetti = gestionale.cerca_progetti()
        
        if progetti:
            progetti_data = []
            for p in progetti:
                prezzo = p.calcola_prezzo_finale()
                progetti_data.append({
                    "ID": p.id,
                    "Codice": p.codice_univoco,
                    "Nome": p.nome,
                    "Cliente": f"{p.cliente.nome} {p.cliente.cognome}",
                    "Via": p.via or "N/A",
                    "Stato": p.stato,
                    "Fatt.": p.codice or "N/A",
                    "Prezzo (€)": f"{prezzo:.2f}",
                    "Data Inizio": str(p.data_inizio) if p.data_inizio else "N/A"
                })
            st.dataframe(progetti_data, use_container_width=True)
            st.success(f"✅ Trovati {len(progetti)} progetti")
        else:
            st.warning("⚠️ Nessun progetto trovato")
    
    # Tab 2: Nuovo Progetto
    with tabs[1]:
        st.markdown("### ➕ Crea Nuovo Progetto")
        
        clienti = gestionale.cerca_clienti()
        if not clienti:
            st.warning("⚠️ Nessun cliente disponibile. Aggiungi prima un cliente!")
        else:
            with st.form("add_progetto_form"):
                col1, col2 = st.columns(2)
                with col1:
                    nome = st.text_input("Nome Progetto *", key="add_prog_nome")
                    cliente_options = {f"{c.id} - {c.nome} {c.cognome}": c.id for c in clienti}
                    selected_cliente = st.selectbox("Cliente *", list(cliente_options.keys()))
                    via = st.text_input("Via/Indirizzo", key="add_prog_via")
                    data_inizio = st.date_input("Data Inizio", value=date.today(), key="add_prog_data_inizio")
                
                with col2:
                    descrizione = st.text_area("Descrizione", key="add_prog_descrizione")
                    stato = st.selectbox("Stato", ["in_corso", "completato", "sospeso", "annullato"], key="add_prog_stato")
                    data_fine = st.date_input("Data Fine (opzionale)", value=None, key="add_prog_data_fine")
                
                force = st.checkbox("Forza creazione (ignora duplicati per stesso cliente)", key="add_prog_force")
                submit = st.form_submit_button("➕ Crea Progetto")
                
                if submit:
                    if not nome or not selected_cliente:
                        st.error("❌ Nome progetto e Cliente sono obbligatori!")
                    else:
                        try:
                            cliente_id = cliente_options[selected_cliente]
                            progetto = gestionale.aggiungi_progetto(
                                nome=nome,
                                cliente_id=cliente_id,
                                via=via if via else None,
                                descrizione=descrizione if descrizione else None,
                                data_inizio=data_inizio,
                                data_fine=data_fine if data_fine else None,
                                stato=stato,
                                force_duplicato=force
                            )
                            st.success(f"✅ Progetto '{progetto.nome}' creato con successo! (Codice: {progetto.codice_univoco})")
                            st.session_state.db_session.commit()
                        except ProgettoDuplicatoWarning as e:
                            st.warning(f"⚠️ {str(e)}\nSpunta 'Forza creazione' per procedere comunque.")
                        except Exception as e:
                            st.error(f"❌ Errore: {str(e)}")
                            st.session_state.db_session.rollback()
    
    # Tab 3: Modifica Progetto
    with tabs[2]:
        st.markdown("### ✏️ Modifica Progetto")
        
        progetti_mod = gestionale.cerca_progetti()
        if progetti_mod:
            progetto_options = {f"{p.id} - {p.nome} ({p.cliente.nome} {p.cliente.cognome})": p.id for p in progetti_mod}
            selected_progetto = st.selectbox("Seleziona Progetto", list(progetto_options.keys()))
            
            if selected_progetto:
                progetto_id = progetto_options[selected_progetto]
                progetto = gestionale.get_progetto(progetto_id)
                
                with st.form("mod_progetto_form"):
                    col1, col2 = st.columns(2)
                    with col1:
                        nome_mod = st.text_input("Nome", value=progetto.nome)
                        via_mod = st.text_input("Via", value=progetto.via or "")
                        data_inizio_mod = st.date_input("Data Inizio", value=progetto.data_inizio or date.today())
                        stato_mod = st.selectbox("Stato", ["in_corso", "completato", "sospeso", "annullato"], 
                                                index=["in_corso", "completato", "sospeso", "annullato"].index(progetto.stato))
                    
                    with col2:
                        descrizione_mod = st.text_area("Descrizione", value=progetto.descrizione or "")
                        data_fine_mod = st.date_input("Data Fine", value=progetto.data_fine if progetto.data_fine else None)
                        codice_mod = st.selectbox("Codice Fatturazione", ["", "DF", "FA"], 
                                                  index=["", "DF", "FA"].index(progetto.codice) if progetto.codice else 0)
                    
                    submit_mod = st.form_submit_button("💾 Salva Modifiche")
                    
                    if submit_mod:
                        try:
                            gestionale.modifica_progetto(
                                progetto_id=progetto_id,
                                nome=nome_mod if nome_mod != progetto.nome else None,
                                via=via_mod if via_mod != (progetto.via or "") else None,
                                descrizione=descrizione_mod if descrizione_mod != (progetto.descrizione or "") else None,
                                data_inizio=data_inizio_mod if data_inizio_mod != progetto.data_inizio else None,
                                data_fine=data_fine_mod if data_fine_mod != progetto.data_fine else None,
                                stato=stato_mod if stato_mod != progetto.stato else None,
                                codice=codice_mod if codice_mod != (progetto.codice or "") else None
                            )
                            st.success(f"✅ Progetto aggiornato con successo!")
                            st.session_state.db_session.commit()
                        except Exception as e:
                            st.error(f"❌ Errore: {str(e)}")
                            st.session_state.db_session.rollback()
        else:
            st.info("ℹ️ Nessun progetto disponibile per la modifica")
    
    # Tab 4: Dettaglio Progetto
    with tabs[3]:
        st.markdown("### 👁️ Dettaglio Progetto")
        
        progetti_det = gestionale.cerca_progetti()
        if progetti_det:
            progetto_det_options = {f"{p.id} - {p.nome}": p.id for p in progetti_det}
            selected_progetto_det = st.selectbox("Seleziona Progetto", list(progetto_det_options.keys()), key="det_prog")
            
            if selected_progetto_det:
                progetto_id_det = progetto_det_options[selected_progetto_det]
                progetto = gestionale.get_progetto(progetto_id_det)
                
                # Informazioni base
                st.markdown(f"## 📋 {progetto.nome}")
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Codice Univoco", progetto.codice_univoco)
                    st.metric("Stato", progetto.stato)
                with col2:
                    st.metric("Cliente", f"{progetto.cliente.nome} {progetto.cliente.cognome}")
                    st.metric("Fatturazione", progetto.codice or "N/A")
                with col3:
                    prezzo_totale = progetto.calcola_prezzo_finale()
                    st.metric("Prezzo Totale", f"€ {prezzo_totale:.2f}")
                    st.metric("N° Giornate", len(progetto.giornate))
                
                st.markdown("---")
                
                # Dettagli
                st.markdown("### 📝 Dettagli")
                col1, col2 = st.columns(2)
                with col1:
                    st.write(f"**Via/Indirizzo:** {progetto.via or 'Non specificata'}")
                    st.write(f"**Data Inizio:** {progetto.data_inizio or 'Non definita'}")
                with col2:
                    st.write(f"**Descrizione:** {progetto.descrizione or 'Non specificata'}")
                    st.write(f"**Data Fine:** {progetto.data_fine or 'Non definita'}")
                
                # Materiali utilizzati
                st.markdown("### 📦 Materiali Utilizzati")
                if progetto.materiali_usati:
                    mat_data = []
                    for mu in progetto.materiali_usati:
                        mat_data.append({
                            "Materiale": mu.materiale.nome,
                            "Quantità": mu.quantita,
                            "Prezzo Unitario (€)": f"{mu.materiale.prezzo_unitario:.2f}",
                            "Totale (€)": f"{mu.get_prezzo_totale():.2f}"
                        })
                    st.dataframe(mat_data, use_container_width=True)
                else:
                    st.info("Nessun materiale utilizzato")
                
                # Giornate
                st.markdown("### 📅 Giornate di Lavoro")
                if progetto.giornate:
                    giornate_data = []
                    for g in progetto.giornate:
                        giornate_data.append({
                            "ID": g.id,
                            "Data": str(g.data),
                            "Descrizione": g.descrizione or "N/A",
                            "N° Lavori": len(g.lavori),
                            "N° Materiali": len(g.materiali_usati),
                            "Allegati": len(g.bolle) + len(g.buoni)
                        })
                    st.dataframe(giornate_data, use_container_width=True)
                else:
                    st.info("Nessuna giornata di lavoro registrata")
        else:
            st.info("ℹ️ Nessun progetto disponibile")
    
    # Tab 5: Elimina Progetto
    with tabs[4]:
        st.markdown("### 🗑️ Elimina Progetto")
        st.warning("⚠️ L'eliminazione di un progetto eliminerà anche tutte le giornate associate!")
        
        progetti_del = gestionale.cerca_progetti()
        if progetti_del:
            progetto_del_options = {f"{p.id} - {p.nome} ({len(p.giornate)} giornate)": p.id for p in progetti_del}
            selected_progetto_del = st.selectbox("Seleziona Progetto da Eliminare", list(progetto_del_options.keys()))
            
            if selected_progetto_del:
                progetto_id_del = progetto_del_options[selected_progetto_del]
                progetto_to_del = gestionale.get_progetto(progetto_id_del)
                
                st.error(f"Stai per eliminare: {progetto_to_del.nome}")
                st.warning(f"Verranno eliminate anche {len(progetto_to_del.giornate)} giornate associate!")
                
                if st.button("🗑️ CONFERMA ELIMINAZIONE", type="primary"):
                    try:
                        gestionale.elimina_progetto(progetto_id_del)
                        st.success("✅ Progetto eliminato con successo!")
                        st.session_state.db_session.commit()
                    except Exception as e:
                        st.error(f"❌ Errore: {str(e)}")
                        st.session_state.db_session.rollback()
        else:
            st.info("ℹ️ Nessun progetto disponibile")

# ==================== GIORNATE DI LAVORO ====================
elif current_page == "giornate":
    st.markdown('<div class="main-header">📅 Gestione Giornate di Lavoro</div>', unsafe_allow_html=True)
    
    tabs = st.tabs(["📋 Elenco Giornate", "➕ Nuova Giornata", "👷 Aggiungi Lavoro", "📦 Aggiungi Materiale", "👁️ Dettaglio Giornata"])
    
    # Tab 1: Elenco Giornate
    with tabs[0]:
        st.markdown("### 📋 Elenco Giornate di Lavoro")
        
        progetti = gestionale.cerca_progetti()
        if progetti:
            progetto_options = {f"{p.id} - {p.nome}": p.id for p in progetti}
            selected_progetto = st.selectbox("Filtra per Progetto (opzionale)", ["Tutti"] + list(progetto_options.keys()))
            
            if selected_progetto != "Tutti":
                progetto_id = progetto_options[selected_progetto]
                giornate = gestionale.get_progetti_giornalieri_per_progetto(progetto_id)
            else:
                # Mostra tutte le giornate
                giornate = []
                for p in progetti:
                    giornate.extend(p.giornate)
            
            if giornate:
                giornate_data = []
                for g in giornate:
                    giornate_data.append({
                        "ID": g.id,
                        "Progetto": g.progetto.nome,
                        "Data": str(g.data),
                        "Descrizione": g.descrizione or "N/A",
                        "N° Lavori": len(g.lavori),
                        "N° Materiali": len(g.materiali_usati),
                        "Bolle": len(g.bolle),
                        "Buoni": len(g.buoni)
                    })
                st.dataframe(giornate_data, use_container_width=True)
                st.success(f"✅ Trovate {len(giornate)} giornate")
            else:
                st.warning("⚠️ Nessuna giornata trovata")
        else:
            st.info("ℹ️ Nessun progetto disponibile. Crea prima un progetto!")
    
    # Tab 2: Nuova Giornata
    with tabs[1]:
        st.markdown("### ➕ Crea Nuova Giornata di Lavoro")
        
        progetti = gestionale.cerca_progetti()
        if not progetti:
            st.warning("⚠️ Nessun progetto disponibile. Crea prima un progetto!")
        else:
            with st.form("add_giornata_form"):
                progetto_options = {f"{p.id} - {p.nome}": p.id for p in progetti}
                selected_progetto = st.selectbox("Progetto *", list(progetto_options.keys()))
                
                data_giornata = st.date_input("Data *", value=date.today())
                descrizione_giornata = st.text_area("Descrizione")
                
                submit = st.form_submit_button("➕ Crea Giornata")
                
                if submit:
                    try:
                        progetto_id = progetto_options[selected_progetto]
                        giornata = gestionale.crea_progetto_giornaliero(
                            progetto_id=progetto_id,
                            data=data_giornata,
                            descrizione=descrizione_giornata if descrizione_giornata else None
                        )
                        st.success(f"✅ Giornata creata con successo! (ID: {giornata.id})")
                        st.session_state.db_session.commit()
                    except Exception as e:
                        st.error(f"❌ Errore: {str(e)}")
                        st.session_state.db_session.rollback()
    
    # Tab 3: Aggiungi Lavoro
    with tabs[2]:
        st.markdown("### 👷 Aggiungi Lavoro Operaio a Giornata")
        
        progetti = gestionale.cerca_progetti()
        operai = gestionale.cerca_operai()
        
        if not progetti:
            st.warning("⚠️ Nessun progetto disponibile")
        elif not operai:
            st.warning("⚠️ Nessun operaio disponibile. Aggiungi prima un operaio!")
        else:
            progetto_options = {f"{p.id} - {p.nome}": p.id for p in progetti}
            selected_progetto_lav = st.selectbox("Seleziona Progetto", list(progetto_options.keys()), key="lav_prog")
            
            if selected_progetto_lav:
                progetto_id_lav = progetto_options[selected_progetto_lav]
                giornate_prog = gestionale.get_progetti_giornalieri_per_progetto(progetto_id_lav)
                
                if not giornate_prog:
                    st.warning("⚠️ Nessuna giornata disponibile per questo progetto. Creane una prima!")
                else:
                    giornata_options = {f"{g.id} - {g.data}": g.id for g in giornate_prog}
                    selected_giornata = st.selectbox("Seleziona Giornata", list(giornata_options.keys()))
                    
                    with st.form("add_lavoro_form"):
                        operaio_options = {f"{o.id} - {o.nome} {o.cognome}": o.id for o in operai}
                        selected_operaio = st.selectbox("Operaio *", list(operaio_options.keys()))
                        
                        col1, col2 = st.columns(2)
                        with col1:
                            ora_inizio = st.time_input("Ora Inizio *", value=None)
                        with col2:
                            ora_fine = st.time_input("Ora Fine *", value=None)
                        
                        mezzo = st.text_input("Mezzo/Attrezzatura")
                        descrizione_lav = st.text_area("Descrizione Lavoro")
                        force = st.checkbox("Forza inserimento (ignora sovrapposizioni orarie)")
                        
                        submit_lav = st.form_submit_button("➕ Aggiungi Lavoro")
                        
                        if submit_lav:
                            if not ora_inizio or not ora_fine:
                                st.error("❌ Ora inizio e fine sono obbligatorie!")
                            else:
                                try:
                                    giornata_id = giornata_options[selected_giornata]
                                    operaio_id = operaio_options[selected_operaio]
                                    
                                    lavoro = gestionale.aggiungi_lavoro_operaio(
                                        giornata_id=giornata_id,
                                        operaio_id=operaio_id,
                                        ora_inizio=ora_inizio.strftime("%H:%M"),
                                        ora_fine=ora_fine.strftime("%H:%M"),
                                        mezzo=mezzo if mezzo else None,
                                        descrizione=descrizione_lav if descrizione_lav else None,
                                        force=force
                                    )
                                    st.success(f"✅ Lavoro aggiunto con successo! Ore lavorate: {lavoro.ore_lavorate:.2f}")
                                    st.session_state.db_session.commit()
                                except OrarioSovrappostoException as e:
                                    st.warning(f"⚠️ {str(e)}\nSpunta 'Forza inserimento' per procedere comunque.")
                                except Exception as e:
                                    st.error(f"❌ Errore: {str(e)}")
                                    st.session_state.db_session.rollback()
    
    # Tab 4: Aggiungi Materiale
    with tabs[3]:
        st.markdown("### 📦 Aggiungi Materiale a Giornata")
        
        progetti = gestionale.cerca_progetti()
        materiali = gestionale.cerca_materiali()
        
        if not progetti:
            st.warning("⚠️ Nessun progetto disponibile")
        elif not materiali:
            st.warning("⚠️ Nessun materiale disponibile. Aggiungi prima un materiale!")
        else:
            progetto_options = {f"{p.id} - {p.nome}": p.id for p in progetti}
            selected_progetto_mat = st.selectbox("Seleziona Progetto", list(progetto_options.keys()), key="mat_prog")
            
            if selected_progetto_mat:
                progetto_id_mat = progetto_options[selected_progetto_mat]
                giornate_prog = gestionale.get_progetti_giornalieri_per_progetto(progetto_id_mat)
                
                if not giornate_prog:
                    st.warning("⚠️ Nessuna giornata disponibile per questo progetto. Creane una prima!")
                else:
                    giornata_options = {f"{g.id} - {g.data}": g.id for g in giornate_prog}
                    selected_giornata_mat = st.selectbox("Seleziona Giornata", list(giornata_options.keys()), key="mat_giorn")
                    
                    with st.form("add_materiale_giornata_form"):
                        materiale_options = {f"{m.id} - {m.nome} (€{m.prezzo_unitario:.2f})": m.id for m in materiali}
                        selected_materiale = st.selectbox("Materiale *", list(materiale_options.keys()))
                        
                        quantita = st.number_input("Quantità *", min_value=1, value=1, step=1)
                        assegna_progetto = st.checkbox("Assegna anche al progetto principale", value=True)
                        
                        submit_mat = st.form_submit_button("➕ Aggiungi Materiale")
                        
                        if submit_mat:
                            try:
                                giornata_id = giornata_options[selected_giornata_mat]
                                materiale_id = materiale_options[selected_materiale]
                                
                                gestionale.aggiungi_materiale_giornata(
                                    giornata_id=giornata_id,
                                    materiale_id=materiale_id,
                                    quantita=quantita,
                                    assegna_anche_al_progetto=assegna_progetto
                                )
                                st.success(f"✅ Materiale aggiunto con successo!")
                                st.session_state.db_session.commit()
                            except Exception as e:
                                st.error(f"❌ Errore: {str(e)}")
                                st.session_state.db_session.rollback()
    
    # Tab 5: Dettaglio Giornata
    with tabs[4]:
        st.markdown("### 👁️ Dettaglio Giornata")
        
        progetti = gestionale.cerca_progetti()
        if progetti:
            progetto_options = {f"{p.id} - {p.nome}": p.id for p in progetti}
            selected_progetto_det = st.selectbox("Seleziona Progetto", list(progetto_options.keys()), key="det_giorn_prog")
            
            if selected_progetto_det:
                progetto_id_det = progetto_options[selected_progetto_det]
                giornate_prog = gestionale.get_progetti_giornalieri_per_progetto(progetto_id_det)
                
                if giornate_prog:
                    giornata_det_options = {f"{g.id} - {g.data}": g.id for g in giornate_prog}
                    selected_giornata_det = st.selectbox("Seleziona Giornata", list(giornata_det_options.keys()), key="det_giorn")
                    
                    if selected_giornata_det:
                        giornata_id_det = giornata_det_options[selected_giornata_det]
                        dettaglio = gestionale.get_dettaglio_giornata(giornata_id_det)
                        
                        if dettaglio:
                            st.markdown(f"## 📅 Giornata del {dettaglio['data']}")
                            st.write(f"**Progetto:** {dettaglio['progetto']}")
                            st.write(f"**Descrizione:** {dettaglio['descrizione']}")
                            
                            # Lavori
                            st.markdown("### 👷 Lavori Effettuati")
                            if dettaglio['lavori']:
                                lavori_data = []
                                for l in dettaglio['lavori']:
                                    lavori_data.append({
                                        "Operaio": l['operaio'],
                                        "Ora Inizio": l['ora_inizio'],
                                        "Ora Fine": l['ora_fine'],
                                        "Ore": f"{l['ore']:.2f}",
                                        "Mezzo": l['mezzo'],
                                        "Descrizione": l['descrizione']
                                    })
                                st.dataframe(lavori_data, use_container_width=True)
                                
                                # Totale ore
                                totale_ore = sum(l['ore'] for l in dettaglio['lavori'])
                                st.metric("Totale Ore Lavorate", f"{totale_ore:.2f}")
                            else:
                                st.info("Nessun lavoro registrato")
                            
                            # Materiali
                            st.markdown("### 📦 Materiali Utilizzati")
                            if dettaglio['materiali']:
                                mat_data = []
                                for m in dettaglio['materiali']:
                                    mat_data.append({
                                        "Materiale": m['materiale'],
                                        "Quantità": m['quantita'],
                                        "Prezzo Unit. (€)": f"{m['prezzo_unitario']:.2f}",
                                        "Totale (€)": f"{m['prezzo_totale']:.2f}"
                                    })
                                st.dataframe(mat_data, use_container_width=True)
                                
                                # Totale materiali
                                totale_materiali = sum(m['prezzo_totale'] for m in dettaglio['materiali'])
                                st.metric("Totale Costo Materiali", f"€ {totale_materiali:.2f}")
                            else:
                                st.info("Nessun materiale utilizzato")
                            
                            # Allegati
                            st.markdown("### 📎 Allegati")
                            col1, col2 = st.columns(2)
                            with col1:
                                st.write(f"**Bolle:** {len(dettaglio['bolle'])}")
                                for b in dettaglio['bolle']:
                                    st.write(f"- {b['path']}")
                            with col2:
                                st.write(f"**Buoni:** {len(dettaglio['buoni'])}")
                                for b in dettaglio['buoni']:
                                    st.write(f"- {b['path']}")
                else:
                    st.warning("⚠️ Nessuna giornata disponibile per questo progetto")
        else:
            st.info("ℹ️ Nessun progetto disponibile")

# Footer
st.sidebar.markdown("---")
st.sidebar.markdown("### ℹ️ Info")
st.sidebar.markdown("**Gestionale Irrigazione v1.0**")
st.sidebar.markdown("Sistema di gestione completo per aziende di irrigazione")
