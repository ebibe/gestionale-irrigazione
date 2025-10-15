"""
Services package - Contiene la logica di business per il gestionale
"""
from services.cliente_service import ClienteService, DuplicateWarning as ClienteDuplicateWarning
from services.operaio_service import OperaioService, DuplicateWarning as OperaioDuplicateWarning
from services.materiale_service import MaterialeService
from services.progetto_service import ProgettoService

__all__ = [
    'ClienteService', 'ClienteDuplicateWarning',
    'OperaioService', 'OperaioDuplicateWarning',
    'MaterialeService',
    'ProgettoService'
]
