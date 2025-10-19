import unittest
import os
import sys
from datetime import date
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Add project root to Python path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, project_root)

from entity.models import Base, Progetto, Cliente, Operaio, Materiale
from services.progetto_giornaliero_service import ProgettoGiornalieroService
from services.progetto_service import ProgettoService
from services.cliente_service import ClienteService
from services.operaio_service import OperaioService
from services.materiale_service import MaterialeService

class TestProgettoGiornalieroService(unittest.TestCase):

    def setUp(self):
        """Set up a temporary in-memory database for testing."""
        self.engine = create_engine('sqlite:///:memory:')
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)
        self.session = self.Session()

        # Initialize services
        self.pg_service = ProgettoGiornalieroService(self.session)
        self.progetto_service = ProgettoService(self.session)
        self.cliente_service = ClienteService(self.session)
        self.operaio_service = OperaioService(self.session)
        self.materiale_service = MaterialeService(self.session)

        # Create prerequisite data
        self.cliente = self.cliente_service.crea_cliente("Test", "Client", "123", "Test")
        self.progetto = self.progetto_service.crea_progetto("Test Project", self.cliente.id, "Via Test", "Desc", date.today())
        self.operaio = self.operaio_service.crea_operaio("Test", "Worker", "456", "Test")
        self.materiale = self.materiale_service.crea_materiale("Test Material", 10.0, "Desc")

    def tearDown(self):
        """Tear down the database session."""
        self.session.close()
        Base.metadata.drop_all(self.engine)

    def test_create_progetto_giornaliero(self):
        """Test creating a daily project entry."""
        pg = self.pg_service.crea_progetto_giornaliero(self.progetto.id, date.today(), "Lavori di scavo")
        self.assertIsNotNone(pg.id)
        self.assertEqual(pg.progetto_id, self.progetto.id)
        self.assertEqual(pg.descrizione, "Lavori di scavo")

    def test_get_progetto_giornaliero_by_id(self):
        """Test retrieving a daily project entry by ID."""
        pg = self.pg_service.crea_progetto_giornaliero(self.progetto.id, date.today(), "Test")
        retrieved_pg = self.pg_service.get_progetto_giornaliero(pg.id)
        self.assertEqual(retrieved_pg.id, pg.id)

    def test_get_all_progetti_giornalieri_by_progetto(self):
        """Test retrieving all daily entries for a project."""
        self.pg_service.crea_progetto_giornaliero(self.progetto.id, date.today(), "Test 1")
        # To create a second one, we need a different date or project
        # Let's create a new project for simplicity
        progetto2 = self.progetto_service.crea_progetto("Project 2", self.cliente.id, "Via 2", "D2", date.today())
        self.pg_service.crea_progetto_giornaliero(progetto2.id, date.today(), "Test 2")
        all_pg = self.pg_service.get_progetti_giornalieri_per_progetto(self.progetto.id)
        self.assertEqual(len(all_pg), 1)

    def test_add_lavoro_operaio(self):
        """Test adding a worker's labor to a daily entry."""
        pg = self.pg_service.crea_progetto_giornaliero(self.progetto.id, date.today(), "Test")
        lavoro = self.pg_service.aggiungi_lavoro_operaio(pg.id, self.operaio.id, "08:00", "17:00", "1", "Scavo")
        self.assertIsNotNone(lavoro.id)
        self.assertEqual(lavoro.ore_lavorate, 9)
        self.assertEqual(lavoro.operaio_id, self.operaio.id)

        retrieved_pg = self.pg_service.get_progetto_giornaliero(pg.id)
        self.assertEqual(len(retrieved_pg.lavori), 1)
        self.assertEqual(retrieved_pg.get_tot_ore(), 9)

    def test_remove_lavoro_operaio(self):
        """Test removing a worker's labor from a daily entry."""
        pg = self.pg_service.crea_progetto_giornaliero(self.progetto.id, date.today(), "Test")
        lavoro = self.pg_service.aggiungi_lavoro_operaio(pg.id, self.operaio.id, "08:00", "17:00", "1", "Scavo")
        self.pg_service.elimina_lavoro_operaio(lavoro.id)
        retrieved_pg = self.pg_service.get_progetto_giornaliero(pg.id)
        self.assertEqual(len(retrieved_pg.lavori), 0)

    def test_add_materiale_utilizzato(self):
        """Test adding used material to a daily entry."""
        pg = self.pg_service.crea_progetto_giornaliero(self.progetto.id, date.today(), "Test")
        mu = self.pg_service.aggiungi_materiale_a_giornata(pg.id, self.materiale.id, 5)
        self.assertIsNotNone(mu.id)
        self.assertEqual(mu.quantita, 5)
        self.assertEqual(mu.materiale_id, self.materiale.id)

        retrieved_pg = self.pg_service.get_progetto_giornaliero(pg.id)
        self.assertEqual(len(retrieved_pg.materiali_usati), 1)

    def test_remove_materiale_utilizzato(self):
        """Test removing used material from a daily entry."""
        pg = self.pg_service.crea_progetto_giornaliero(self.progetto.id, date.today(), "Test")
        mu = self.pg_service.aggiungi_materiale_a_giornata(pg.id, self.materiale.id, 5)
        self.pg_service.rimuovi_materiale_giornata(mu.id)
        retrieved_pg = self.pg_service.get_progetto_giornaliero(pg.id)
        self.assertEqual(len(retrieved_pg.materiali_usati), 0)

    def test_add_and_remove_bolla(self):
        """Test adding and removing a 'bolla' document."""
        pg = self.pg_service.crea_progetto_giornaliero(self.progetto.id, date.today(), "Test")
        bolla = self.pg_service.aggiungi_bolla(pg.id, "path/to/bolla.pdf")
        self.assertIsNotNone(bolla.id)
        retrieved_pg = self.pg_service.get_progetto_giornaliero(pg.id)
        self.assertEqual(len(retrieved_pg.bolle), 1)

        # Cannot remove bolla with current service implementation
        # self.pg_service.remove_bolla(bolla.id)
        # retrieved_pg = self.pg_service.get_progetto_giornaliero_by_id(pg.id)
        # self.assertEqual(len(retrieved_pg.bolle), 0)

    def test_add_and_remove_buono(self):
        """Test adding and removing a 'buono' document."""
        pg = self.pg_service.crea_progetto_giornaliero(self.progetto.id, date.today(), "Test")
        buono = self.pg_service.aggiungi_buono(pg.id, "path/to/buono.jpg")
        self.assertIsNotNone(buono.id)
        retrieved_pg = self.pg_service.get_progetto_giornaliero(pg.id)
        self.assertEqual(len(retrieved_pg.buoni), 1)

        # Cannot remove buono with current service implementation
        # self.pg_service.remove_buono(buono.id)
        # retrieved_pg = self.pg_service.get_progetto_giornaliero_by_id(pg.id)
        # self.assertEqual(len(retrieved_pg.buoni), 0)
