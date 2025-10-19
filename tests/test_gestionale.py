import unittest
import os
import sys
from datetime import date
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Add project root to Python path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, project_root)

from gestionale import Gestionale
from entity.models import Base

class TestGestionale(unittest.TestCase):

    def setUp(self):
        """Set up a temporary in-memory database for testing."""
        self.engine = create_engine('sqlite:///:memory:')
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)
        self.session = self.Session()
        self.gestionale = Gestionale(self.session)

    def tearDown(self):
        """Tear down the database session."""
        self.session.close()
        Base.metadata.drop_all(self.engine)

    def test_aggiungi_cliente(self):
        """Test adding a new client."""
        cliente = self.gestionale.aggiungi_cliente("Mario", "Rossi", "1234567890", "Test description")
        self.assertIsNotNone(cliente.id)
        self.assertEqual(cliente.nome, "MARIO")
        self.assertEqual(cliente.cognome, "ROSSI")

    def test_aggiungi_operaio(self):
        """Test adding a new worker."""
        operaio = self.gestionale.aggiungi_operaio("Giuseppe", "Verdi", "1234567890", "Note di prova")
        self.assertIsNotNone(operaio.id)
        self.assertEqual(operaio.nome, "GIUSEPPE")
        self.assertEqual(operaio.cognome, "VERDI")

    def test_aggiungi_materiale(self):
        """Test adding a new material."""
        materiale = self.gestionale.aggiungi_materiale("Tubo", 10.5, "Tubo in PVC")
        self.assertIsNotNone(materiale.id)
        self.assertEqual(materiale.nome, "TUBO")
        self.assertEqual(materiale.prezzo_unitario, 10.5)

    def test_aggiungi_progetto(self):
        """Test adding a new project."""
        cliente = self.gestionale.aggiungi_cliente("Test", "Client", "12345", "Test")
        progetto = self.gestionale.aggiungi_progetto(
            nome="Nuovo Progetto",
            cliente_id=cliente.id,
            via="Via Prova 123",
            descrizione="Descrizione progetto",
            data_inizio=date(2023, 1, 1)
        )
        self.assertIsNotNone(progetto.id)
        self.assertEqual(progetto.nome, "NUOVO PROGETTO")
        self.assertIn("TC_NUOVO_PROGETTO_20230101", progetto.codice_univoco)
        self.assertEqual(progetto.cliente_id, cliente.id)

    def test_crea_progetto_giornaliero(self):
        """Test creating a daily project entry."""
        cliente = self.gestionale.aggiungi_cliente("Test", "Client", "123", "Test")
        progetto = self.gestionale.aggiungi_progetto("Test Project", cliente.id, "Via Test", "Desc", date.today())
        pg = self.gestionale.crea_progetto_giornaliero(progetto.id, date.today(), "Lavori di scavo")
        self.assertIsNotNone(pg.id)
        self.assertEqual(pg.progetto_id, progetto.id)
        self.assertEqual(pg.descrizione, "Lavori di scavo")

    def test_aggiungi_lavoro_operaio(self):
        """Test adding a worker's labor to a daily entry."""
        cliente = self.gestionale.aggiungi_cliente("Test", "Client", "123", "Test")
        progetto = self.gestionale.aggiungi_progetto("Test Project", cliente.id, "Via Test", "Desc", date.today())
        operaio = self.gestionale.aggiungi_operaio("Test", "Worker", "456", "Test")
        pg = self.gestionale.crea_progetto_giornaliero(progetto.id, date.today(), "Test")
        lavoro = self.gestionale.aggiungi_lavoro_operaio(pg.id, operaio.id, "08:00", "17:00", "1", "Scavo")
        self.assertIsNotNone(lavoro.id)
        self.assertEqual(lavoro.ore_lavorate, 9)
        self.assertEqual(lavoro.operaio_id, operaio.id)

    def test_modifica_cliente(self):
        """Test modifying an existing client."""
        cliente = self.gestionale.aggiungi_cliente("Mario", "Rossi", "1234567890", "Test description")
        cliente_id = cliente.id
        cliente_modificato = self.gestionale.modifica_cliente(cliente_id, nome="Luigi", cognome="Bianchi", telefono="0987654321")
        self.assertEqual(cliente_modificato.id, cliente_id)
        self.assertEqual(cliente_modificato.nome, "LUIGI")
        self.assertEqual(cliente_modificato.cognome, "BIANCHI")
        self.assertEqual(cliente_modificato.telefono, "0987654321")
        # Verifica che la modifica persista nel database
        cliente_recuperato = self.gestionale.get_cliente(cliente_id)
        self.assertEqual(cliente_recuperato.nome, "LUIGI")

    def test_elimina_cliente(self):
        """Test deleting a client."""
        cliente = self.gestionale.aggiungi_cliente("Mario", "Rossi", "1234567890", "Test description")
        cliente_id = cliente.id
        self.gestionale.elimina_cliente(cliente_id)
        # Verifica che il cliente sia stato eliminato
        self.assertIsNone(self.gestionale.get_cliente(cliente_id))

    def test_cerca_clienti(self):
        """Test searching for clients."""
        self.gestionale.aggiungi_cliente("Mario", "Rossi", "1234567890", "Test description")
        self.gestionale.aggiungi_cliente("Luigi", "Bianchi", "0987654321", "Another client")
        self.gestionale.aggiungi_cliente("Maria", "Verdi", "1122334455", "Female client")

        # Ricerca per nome
        risultati = self.gestionale.cerca_clienti("Mario")
        self.assertEqual(len(risultati), 1)
        self.assertEqual(risultati[0].nome, "MARIO")

        # Ricerca per cognome
        risultati = self.gestionale.cerca_clienti("Bian")
        self.assertEqual(len(risultati), 1)
        self.assertEqual(risultati[0].cognome, "BIANCHI")

        # Ricerca che restituisce più risultati
        risultati = self.gestionale.cerca_clienti("ri")
        self.assertGreaterEqual(len(risultati), 2)  # Dovrebbe trovare sia Mario che Maria

        # Recupera tutti i clienti
        tutti = self.gestionale.cerca_clienti()
        self.assertEqual(len(tutti), 3)

    def test_modifica_operaio(self):
        """Test modifying an existing worker."""
        operaio = self.gestionale.aggiungi_operaio("Giuseppe", "Verdi", "1234567890", "Note di prova")
        operaio_id = operaio.id
        operaio_modificato = self.gestionale.modifica_operaio(operaio_id, nome="Antonio", cognome="Neri", telefono="5556667777")
        self.assertEqual(operaio_modificato.id, operaio_id)
        self.assertEqual(operaio_modificato.nome, "ANTONIO")
        self.assertEqual(operaio_modificato.cognome, "NERI")
        self.assertEqual(operaio_modificato.telefono, "5556667777")

    def test_modifica_materiale(self):
        """Test modifying an existing material."""
        materiale = self.gestionale.aggiungi_materiale("Tubo", 10.5, "Tubo in PVC")
        materiale_id = materiale.id
        materiale_modificato = self.gestionale.modifica_materiale(materiale_id, nome="Raccordo", prezzo_unitario=15.75)
        self.assertEqual(materiale_modificato.id, materiale_id)
        self.assertEqual(materiale_modificato.nome, "RACCORDO")
        self.assertEqual(materiale_modificato.prezzo_unitario, 15.75)

    def test_aggiungi_materiale_usato(self):
        """Test adding a used material to a project."""
        cliente = self.gestionale.aggiungi_cliente("Test", "Client", "123", "Test")
        progetto = self.gestionale.aggiungi_progetto("Test Project", cliente.id, "Via Test", "Desc", date.today())
        pg = self.gestionale.crea_progetto_giornaliero(progetto.id, date.today(), "Test")
        materiale = self.gestionale.aggiungi_materiale("Tubo", 10.5, "Tubo in PVC")

        # Aggiungi materiale utilizzato al progetto giornaliero
        materiale_usato = self.gestionale.aggiungi_materiale_usato(
            pg.id, materiale.id, 5, progetto.id
        )

        self.assertIsNotNone(materiale_usato.id)
        self.assertEqual(materiale_usato.materiale_id, materiale.id)
        self.assertEqual(materiale_usato.quantita, 5)
        self.assertEqual(materiale_usato.giornata_id, pg.id)
        self.assertEqual(materiale_usato.progetto_id, progetto.id)

        # Verifica il calcolo del prezzo totale
        self.assertEqual(materiale_usato.get_prezzo_totale(), 10.5 * 5)

    def test_calcola_prezzo_finale(self):
        """Test calculating the final price of a project."""
        # Crea cliente e progetto
        cliente = self.gestionale.aggiungi_cliente("Test", "Client", "123", "Test")
        progetto = self.gestionale.aggiungi_progetto("Test Project", cliente.id, "Via Test", "Desc", date.today())
        pg = self.gestionale.crea_progetto_giornaliero(progetto.id, date.today(), "Test")

        # Crea materiali e aggiungi al progetto
        materiale1 = self.gestionale.aggiungi_materiale("Tubo", 10.5, "Tubo in PVC")
        materiale2 = self.gestionale.aggiungi_materiale("Raccordo", 5.25, "Raccordo in ottone")

        self.gestionale.aggiungi_materiale_usato(pg.id, materiale1.id, 5, progetto.id)
        self.gestionale.aggiungi_materiale_usato(pg.id, materiale2.id, 10, progetto.id)

        # Calcola prezzo finale
        prezzo_finale = progetto.calcola_prezzo_finale()
        self.assertEqual(prezzo_finale, (10.5 * 5) + (5.25 * 10))  # 5 tubi + 10 raccordi

    def test_modifica_progetto(self):
        """Test modifying an existing project."""
        cliente = self.gestionale.aggiungi_cliente("Test", "Client", "123", "Test")
        progetto = self.gestionale.aggiungi_progetto("Test Project", cliente.id, "Via Test", "Desc", date.today())
        progetto_id = progetto.id

        # Modifica progetto
        nuova_data_fine = date(2025, 12, 31)
        progetto_modificato = self.gestionale.modifica_progetto(
            progetto_id,
            nome="Progetto Aggiornato",
            via="Via Nuova 456",
            stato="completato",
            data_fine=nuova_data_fine
        )

        self.assertEqual(progetto_modificato.id, progetto_id)
        self.assertEqual(progetto_modificato.nome, "PROGETTO AGGIORNATO")
        self.assertEqual(progetto_modificato.via, "Via Nuova 456")
        self.assertEqual(progetto_modificato.stato, "completato")
        self.assertEqual(progetto_modificato.data_fine, nuova_data_fine)

if __name__ == '__main__':
    unittest.main()
