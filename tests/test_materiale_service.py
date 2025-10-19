import unittest
import os
import sys
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Add project root to Python path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, project_root)

from entity.models import Base, Materiale
from services.materiale_service import MaterialeService

class TestMaterialeService(unittest.TestCase):

    def setUp(self):
        """Set up a temporary in-memory database for testing."""
        self.engine = create_engine('sqlite:///:memory:')
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)
        self.session = self.Session()
        self.materiale_service = MaterialeService(self.session)

    def tearDown(self):
        """Tear down the database session."""
        self.session.close()
        Base.metadata.drop_all(self.engine)

    def test_create_materiale(self):
        """Test creating a new material."""
        materiale = self.materiale_service.crea_materiale("Tubo", 10.5, "Tubo in PVC")
        self.assertIsNotNone(materiale.id)
        self.assertEqual(materiale.nome, "TUBO")
        self.assertEqual(materiale.prezzo_unitario, 10.5)

    def test_get_all_materiali(self):
        """Test retrieving all materials."""
        self.materiale_service.crea_materiale("Tubo", 10.5, "Tubo in PVC")
        self.materiale_service.crea_materiale("Gomito", 2.5, "Gomito a 90 gradi")
        materiali = self.materiale_service.get_tutti_materiali()
        self.assertEqual(len(materiali), 2)

    def test_get_materiale_by_id(self):
        """Test retrieving a material by ID."""
        materiale = self.materiale_service.crea_materiale("Tubo", 10.5, "Tubo in PVC")
        retrieved_materiale = self.materiale_service.get_materiale(materiale.id)
        self.assertEqual(retrieved_materiale.id, materiale.id)
        self.assertEqual(retrieved_materiale.nome, "TUBO")

    def test_update_materiale(self):
        """Test updating a material's information."""
        materiale = self.materiale_service.crea_materiale("Tubo", 10.5, "Tubo in PVC")
        updated_data = {"nome": "Tubo flessibile", "prezzo_unitario": 12.0}
        updated_materiale = self.materiale_service.aggiorna_materiale(materiale.id, **updated_data)
        self.assertEqual(updated_materiale.nome, "TUBO FLESSIBILE")
        self.assertEqual(updated_materiale.prezzo_unitario, 12.0)

    def test_delete_materiale(self):
        """Test deleting a material."""
        materiale = self.materiale_service.crea_materiale("Tubo", 10.5, "Tubo in PVC")
        self.materiale_service.elimina_materiale(materiale.id)
        deleted_materiale = self.materiale_service.get_materiale(materiale.id)
        self.assertIsNone(deleted_materiale)

if __name__ == '__main__':
    unittest.main()
