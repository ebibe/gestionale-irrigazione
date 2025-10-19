import unittest
import os
import sys
from datetime import date
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Add project root to Python path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, project_root)

from entity.models import Base, Progetto, Cliente
from services.progetto_service import ProgettoService
from services.cliente_service import ClienteService

class TestProgettoService(unittest.TestCase):

    def setUp(self):
        """Set up a temporary in-memory database for testing."""
        self.engine = create_engine('sqlite:///:memory:')
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)
        self.session = self.Session()
        self.progetto_service = ProgettoService(self.session)
        self.cliente_service = ClienteService(self.session)

        # Create a client for project association
        self.cliente = self.cliente_service.crea_cliente("Test", "Client", "12345", "Test")

    def tearDown(self):
        """Tear down the database session."""
        self.session.close()
        Base.metadata.drop_all(self.engine)

    def test_create_progetto(self):
        """Test creating a new project."""
        progetto = self.progetto_service.crea_progetto(
            nome="Nuovo Progetto",
            via="Via Prova 123",
            cliente_id=self.cliente.id,
            descrizione="Descrizione progetto",
            data_inizio=date(2023, 1, 1)
        )
        self.assertIsNotNone(progetto.id)
        self.assertEqual(progetto.nome, "NUOVO PROGETTO")
        self.assertIn("TC_NUOVO_PROGETTO_20230101", progetto.codice_univoco)
        self.assertEqual(progetto.cliente_id, self.cliente.id)

    def test_get_all_progetti(self):
        """Test retrieving all projects."""
        self.progetto_service.crea_progetto("P1", self.cliente.id, "V1", "D1", date(2023, 1, 1))
        self.progetto_service.crea_progetto("P2", self.cliente.id, "V2", "D2", date(2023, 1, 2))
        progetti = self.progetto_service.get_tutti_progetti()
        self.assertEqual(len(progetti), 2)

    def test_get_progetto_by_id(self):
        """Test retrieving a project by ID."""
        progetto = self.progetto_service.crea_progetto("P1", self.cliente.id, "V1", "D1", date(2023, 1, 1))
        retrieved = self.progetto_service.get_progetto(progetto.id)
        self.assertEqual(retrieved.id, progetto.id)
        self.assertEqual(retrieved.nome, "P1")

    def test_update_progetto(self):
        """Test updating a project's information."""
        progetto = self.progetto_service.crea_progetto("P1", self.cliente.id, "V1", "D1", date(2023, 1, 1))
        update_data = {"nome": "Progetto Aggiornato", "stato": "completato"}
        updated = self.progetto_service.aggiorna_progetto(progetto.id, **update_data)
        self.assertEqual(updated.nome, "PROGETTO AGGIORNATO")
        self.assertEqual(updated.stato, "completato")

    def test_delete_progetto(self):
        """Test deleting a project."""
        progetto = self.progetto_service.crea_progetto("P1", self.cliente.id, "V1", "D1", date(2023, 1, 1))
        self.progetto_service.elimina_progetto(progetto.id)
        deleted = self.progetto_service.get_progetto(progetto.id)
        self.assertIsNone(deleted)

if __name__ == '__main__':
    unittest.main()
