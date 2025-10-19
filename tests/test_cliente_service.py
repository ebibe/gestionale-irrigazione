import unittest
import os
import sys
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Add project root to Python path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, project_root)

from entity.models import Base, Cliente
from services.cliente_service import ClienteService

class TestClienteService(unittest.TestCase):

    def setUp(self):
        """Set up a temporary in-memory database for testing."""
        self.engine = create_engine('sqlite:///:memory:')
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)
        self.session = self.Session()
        self.cliente_service = ClienteService(self.session)

    def tearDown(self):
        """Tear down the database session."""
        self.session.close()
        Base.metadata.drop_all(self.engine)

    def test_create_cliente(self):
        """Test creating a new client."""
        cliente = self.cliente_service.crea_cliente("Mario", "Rossi", "1234567890", "Test description")
        self.assertIsNotNone(cliente.id)
        self.assertEqual(cliente.nome, "MARIO")
        self.assertEqual(cliente.cognome, "ROSSI")

    def test_get_all_clienti(self):
        """Test retrieving all clients."""
        self.cliente_service.crea_cliente("Mario", "Rossi", "1234567890", "Test description")
        self.cliente_service.crea_cliente("Luigi", "Verdi", "0987654321", "Another description")
        clienti = self.cliente_service.get_tutti_clienti()
        self.assertEqual(len(clienti), 2)

    def test_get_cliente_by_id(self):
        """Test retrieving a client by ID."""
        cliente = self.cliente_service.crea_cliente("Mario", "Rossi", "1234567890", "Test description")
        retrieved_cliente = self.cliente_service.get_cliente(cliente.id)
        self.assertEqual(retrieved_cliente.id, cliente.id)
        self.assertEqual(retrieved_cliente.nome, "MARIO")

    def test_update_cliente(self):
        """Test updating a client's information."""
        cliente = self.cliente_service.crea_cliente("Mario", "Rossi", "1234567890", "Test description")
        updated_data = {"nome": "Giovanni", "telefono": "111222333"}
        updated_cliente = self.cliente_service.aggiorna_cliente(cliente.id, **updated_data)
        self.assertEqual(updated_cliente.nome, "GIOVANNI")
        self.assertEqual(updated_cliente.telefono, "111222333")

    def test_delete_cliente(self):
        """Test deleting a client."""
        cliente = self.cliente_service.crea_cliente("Mario", "Rossi", "1234567890", "Test description")
        self.cliente_service.elimina_cliente(cliente.id)
        deleted_cliente = self.cliente_service.get_cliente(cliente.id)
        self.assertIsNone(deleted_cliente)

if __name__ == '__main__':
    unittest.main()
