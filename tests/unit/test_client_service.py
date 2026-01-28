"""Unit tests for ClientService."""
import pytest
from datetime import date, timedelta
import uuid


class TestClientService:
    """Tests for client management functionality."""

    def test_create_client_success(self, client_service, user_id, sample_client_data):
        """Test successful client creation."""
        client, error = client_service.create_client(
            created_by_id=user_id,
            **sample_client_data
        )

        assert client is not None
        assert error is None
        assert client.first_name == sample_client_data['first_name']
        assert client.last_name == sample_client_data['last_name']
        assert client.email == sample_client_data['email'].lower()

    def test_create_client_duplicate_email(self, client_service, user_id, sample_client_data):
        """Test duplicate email detection."""
        # Create first client
        client1, _ = client_service.create_client(
            created_by_id=user_id,
            **sample_client_data
        )
        assert client1 is not None

        # Try to create with same email
        client2, error = client_service.create_client(
            created_by_id=user_id,
            **sample_client_data
        )

        assert client2 is None
        assert error is not None
        assert 'ya existe' in error

    def test_create_client_potential_duplicate(self, client_service, user_id):
        """Test potential duplicate detection by name and DOB."""
        # Create first client
        client1, _ = client_service.create_client(
            first_name='María',
            last_name='García',
            email='maria.garcia@email.com',
            date_of_birth=date(1985, 3, 15),
            created_by_id=user_id
        )
        assert client1 is not None

        # Try to create with same name and DOB but different email
        client2, error = client_service.create_client(
            first_name='María',
            last_name='García',
            email='mariag85@gmail.com',
            date_of_birth=date(1985, 3, 15),
            created_by_id=user_id
        )

        assert client2 is None
        assert error is not None
        assert 'duplicado' in error.lower()

    def test_get_client_by_id(self, client_service, user_id, sample_client_data):
        """Test retrieving client by ID."""
        created_client, _ = client_service.create_client(
            created_by_id=user_id,
            **sample_client_data
        )

        retrieved_client = client_service.get_client(created_client.id)

        assert retrieved_client is not None
        assert retrieved_client.id == created_client.id
        assert retrieved_client.email == created_client.email

    def test_get_nonexistent_client(self, client_service):
        """Test retrieving non-existent client."""
        client = client_service.get_client('non-existent-id')
        assert client is None

    def test_find_by_email(self, client_service, user_id, sample_client_data):
        """Test finding client by email."""
        created_client, _ = client_service.create_client(
            created_by_id=user_id,
            **sample_client_data
        )

        found_client = client_service.find_by_email(sample_client_data['email'])

        assert found_client is not None
        assert found_client.id == created_client.id

    def test_search_clients_by_nationality(self, client_service, user_id):
        """Test searching clients by nationality."""
        # Create clients with different nationalities
        client_service.create_client(
            first_name='Ana',
            last_name='López',
            email=f'ana.{uuid.uuid4().hex[:8]}@email.com',
            date_of_birth=date(1990, 1, 1),
            created_by_id=user_id,
            nationality='Ecuador'
        )
        client_service.create_client(
            first_name='Pedro',
            last_name='García',
            email=f'pedro.{uuid.uuid4().hex[:8]}@email.com',
            date_of_birth=date(1990, 1, 1),
            created_by_id=user_id,
            nationality='Colombia'
        )

        ecuador_clients = client_service.search_clients(nationality='Ecuador')

        assert len([c for c in ecuador_clients if c.nationality == 'Ecuador']) >= 1

    def test_client_age_calculation(self, client_service, user_id):
        """Test client age calculation."""
        birth_date = date.today() - timedelta(days=365 * 25)  # 25 years ago

        client, _ = client_service.create_client(
            first_name='Test',
            last_name='Age',
            email=f'test.age.{uuid.uuid4().hex[:8]}@email.com',
            date_of_birth=birth_date,
            created_by_id=user_id
        )

        assert client.age == 25

    def test_client_is_adult(self, client_service, user_id):
        """Test adult verification."""
        # Adult client
        adult_birth = date.today() - timedelta(days=365 * 20)
        adult, _ = client_service.create_client(
            first_name='Adult',
            last_name='Client',
            email=f'adult.{uuid.uuid4().hex[:8]}@email.com',
            date_of_birth=adult_birth,
            created_by_id=user_id
        )
        assert adult.is_adult() is True

        # Minor client
        minor_birth = date.today() - timedelta(days=365 * 15)
        minor, _ = client_service.create_client(
            first_name='Minor',
            last_name='Client',
            email=f'minor.{uuid.uuid4().hex[:8]}@email.com',
            date_of_birth=minor_birth,
            created_by_id=user_id
        )
        assert minor.is_adult() is False

    def test_client_full_name(self, client_service, user_id):
        """Test full name property."""
        client, _ = client_service.create_client(
            first_name='Juan',
            last_name='Pérez',
            middle_name='Carlos',
            email=f'juan.{uuid.uuid4().hex[:8]}@email.com',
            date_of_birth=date(1990, 1, 1),
            created_by_id=user_id
        )

        assert 'Juan' in client.full_name
        assert 'Pérez' in client.full_name
