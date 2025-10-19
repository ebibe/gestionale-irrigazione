import unittest
import os
import sys
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Add project root to Python path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, project_root)

from entity.models import Base, Operaio
from services.operaio_service import OperaioService

class TestOperaioService(unittest.TestCase):

    def setUp(self):
        """Set up a temporary in-memory database for testing."""
        self.engine = create_engine('sqlite:///:memory:')
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)
        self.session = self.Session()
        self.operaio_service = OperaioService(self.session)

    def tearDown(self):
        """Tear down the database session."""
        self.session.close()
        Base.metadata.drop_all(self.engine)

    def test_create_operaio(self):
        """Test creating a new worker."""
        operaio = self.operaio_service.crea_operaio("Giuseppe", "Verdi", "1234567890", "Note di prova")
        self.assertIsNotNone(operaio.id)
        self.assertEqual(operaio.nome, "GIUSEPPE")
        self.assertEqual(operaio.cognome, "VERDI")

    def test_get_all_operai(self):
        """Test retrieving all workers."""
        self.operaio_service.crea_operaio("Giuseppe", "Verdi", "1234567890", "Note di prova")
        self.operaio_service.crea_operaio("Antonio", "Bianchi", "0987654321", "Altre note")
        operai = self.operaio_service.get_tutti_operai()
        self.assertEqual(len(operai), 2)

    def test_get_operaio_by_id(self):
        """Test retrieving a worker by ID."""
        operaio = self.operaio_service.crea_operaio("Giuseppe", "Verdi", "1234567890", "Note di prova")
        retrieved_operaio = self.operaio_service.get_operaio(operaio.id)
        self.assertEqual(retrieved_operaio.id, operaio.id)
        self.assertEqual(retrieved_operaio.nome, "GIUSEPPE")

    def test_update_operaio(self):
        """Test updating a worker's information."""
        operaio = self.operaio_service.crea_operaio("Giuseppe", "Verdi", "1234567890", "Note di prova")
        updated_data = {"nome": "Salvatore", "telefono": "111222333"}
        updated_operaio = self.operaio_service.aggiorna_operaio(operaio.id, **updated_data)
        self.assertEqual(updated_operaio.nome, "SALVATORE")
        self.assertEqual(updated_operaio.telefono, "111222333")

    def test_delete_operaio(self):
        """Test deleting a worker."""
        operaio = self.operaio_service.crea_operaio("Giuseppe", "Verdi", "1234567890", "Note di prova")
        self.operaio_service.elimina_operaio(operaio.id)
        deleted_operaio = self.operaio_service.get_operaio(operaio.id)
        self.assertIsNone(deleted_operaio)

if __name__ == '__main__':
    unittest.main()
