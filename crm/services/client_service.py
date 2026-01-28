"""Client management service."""
import uuid
from datetime import datetime, date
from typing import List, Optional, Tuple

from config.firebase_config import get_firestore
from crm.models import Client


class ClientService:
    """Service for managing client operations."""

    COLLECTION = 'clients'

    def __init__(self):
        self.db = get_firestore()

    def create_client(
        self,
        first_name: str,
        last_name: str,
        email: str,
        date_of_birth: date,
        created_by_id: str,
        **kwargs
    ) -> Tuple[Optional[Client], Optional[str]]:
        """
        Create a new client with duplicate detection.

        Returns:
            Tuple of (Client, None) on success or (None, error_message) on failure.
        """
        # Business Rule: Check for duplicate client by email
        existing = self.find_by_email(email)
        if existing:
            return None, f"Cliente con email {email} ya existe en el sistema"

        # Business Rule: Check for potential duplicate by name and DOB
        potential_duplicate = self.find_potential_duplicate(
            first_name, last_name, date_of_birth
        )
        if potential_duplicate:
            return None, (
                f"Posible cliente duplicado encontrado: "
                f"{potential_duplicate.full_name} ({potential_duplicate.email})"
            )

        client_id = str(uuid.uuid4())
        client = Client(
            id=client_id,
            first_name=first_name,
            last_name=last_name,
            email=email,
            date_of_birth=date_of_birth,
            created_by_id=created_by_id,
            middle_name=kwargs.get('middle_name', ''),
            phone_number=kwargs.get('phone_number', ''),
            address=kwargs.get('address', ''),
            nationality=kwargs.get('nationality', ''),
        )

        self.db.collection(self.COLLECTION).document(client_id).set(client.to_dict())
        return client, None

    def get_client(self, client_id: str) -> Optional[Client]:
        """Get client by ID."""
        doc = self.db.collection(self.COLLECTION).document(client_id).get()
        if doc.exists:
            return Client.from_dict(doc.to_dict())
        return None

    def find_by_email(self, email: str) -> Optional[Client]:
        """Find client by email address."""
        results = self.db.collection(self.COLLECTION).where(
            'email', '==', email.lower()
        ).get()

        for doc in results:
            return Client.from_dict(doc.to_dict())
        return None

    def find_potential_duplicate(
        self,
        first_name: str,
        last_name: str,
        date_of_birth: date
    ) -> Optional[Client]:
        """
        Find potential duplicate client by name and date of birth.

        Business Rule: Detect duplicates even if email is different
        to prevent data inconsistency.
        """
        results = self.db.collection(self.COLLECTION).where(
            'firstName', '==', first_name
        ).where(
            'lastName', '==', last_name
        ).get()

        for doc in results:
            client = Client.from_dict(doc.to_dict())
            if client.date_of_birth == date_of_birth:
                return client
        return None

    def update_client(self, client_id: str, **kwargs) -> Tuple[bool, Optional[str]]:
        """Update client information."""
        client = self.get_client(client_id)
        if not client:
            return False, "Cliente no encontrado"

        # Check email uniqueness if email is being changed
        new_email = kwargs.get('email')
        if new_email and new_email != client.email:
            existing = self.find_by_email(new_email)
            if existing and existing.id != client_id:
                return False, f"Email {new_email} ya está en uso"

        update_data = {}
        field_mapping = {
            'first_name': 'firstName',
            'last_name': 'lastName',
            'middle_name': 'middleName',
            'email': 'email',
            'phone_number': 'phoneNumber',
            'address': 'address',
            'nationality': 'nationality',
        }

        for py_field, fb_field in field_mapping.items():
            if py_field in kwargs:
                update_data[fb_field] = kwargs[py_field]

        if update_data:
            self.db.collection(self.COLLECTION).document(client_id).update(update_data)

        return True, None

    def search_clients(
        self,
        query: str = '',
        nationality: str = '',
        limit: int = 50
    ) -> List[Client]:
        """Search clients with filters."""
        collection_ref = self.db.collection(self.COLLECTION)

        if nationality:
            collection_ref = collection_ref.where('nationality', '==', nationality)

        results = collection_ref.get()
        clients = [Client.from_dict(doc.to_dict()) for doc in results]

        # Filter by search query (name or email)
        if query:
            query_lower = query.lower()
            clients = [
                c for c in clients
                if query_lower in c.full_name.lower() or query_lower in c.email.lower()
            ]

        return clients[:limit]

    def get_clients_by_agent(self, agent_id: str) -> List[Client]:
        """Get all clients created by a specific agent."""
        results = self.db.collection(self.COLLECTION).where(
            'createdById', '==', agent_id
        ).get()

        return [Client.from_dict(doc.to_dict()) for doc in results]

    def delete_client(self, client_id: str) -> Tuple[bool, Optional[str]]:
        """
        Delete client (soft delete in production, hard delete for testing).

        Business Rule: Cannot delete clients with active applications.
        """
        from crm.services.application_service import ApplicationService

        app_service = ApplicationService()
        active_apps = app_service.get_active_applications_for_client(client_id)

        if active_apps:
            return False, "No se puede eliminar cliente con solicitudes activas"

        self.db.collection(self.COLLECTION).document(client_id).delete()
        return True, None
