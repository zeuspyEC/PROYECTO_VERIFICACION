"""Unit tests for DocumentService."""
import pytest
from datetime import date, timedelta
import uuid

from crm.models import DocumentType, DocumentStatus


class TestDocumentService:
    """Tests for document management functionality."""

    @pytest.fixture
    def test_client(self, client_service, user_id):
        """Create a test client for documents."""
        client, _ = client_service.create_client(
            first_name='Doc',
            last_name='Client',
            email=f'doc.{uuid.uuid4().hex[:8]}@email.com',
            date_of_birth=date(1990, 1, 1),
            created_by_id=user_id
        )
        return client

    def test_upload_document_success(self, document_service, user_id, test_client):
        """Test successful document upload."""
        doc, error = document_service.upload_document(
            client_id=test_client.id,
            uploaded_by_id=user_id,
            file_name='pasaporte.pdf',
            file_url='/documents/pasaporte.pdf',
            document_type=DocumentType.PASSPORT,
            expiration_date=date.today() + timedelta(days=365)
        )

        assert doc is not None
        assert error is None
        assert doc.status == DocumentStatus.PENDING
        assert doc.version == 1

    def test_upload_passport_requires_expiration(self, document_service, user_id, test_client):
        """Test that passport upload requires expiration date."""
        doc, error = document_service.upload_document(
            client_id=test_client.id,
            uploaded_by_id=user_id,
            file_name='pasaporte.pdf',
            file_url='/documents/pasaporte.pdf',
            document_type=DocumentType.PASSPORT,
            expiration_date=None
        )

        assert doc is None
        assert error is not None
        assert 'vencimiento' in error.lower()

    def test_reject_past_expiration_date(self, document_service, user_id, test_client):
        """Test that past expiration dates are rejected."""
        doc, error = document_service.upload_document(
            client_id=test_client.id,
            uploaded_by_id=user_id,
            file_name='pasaporte.pdf',
            file_url='/documents/pasaporte.pdf',
            document_type=DocumentType.PASSPORT,
            expiration_date=date.today() - timedelta(days=30)
        )

        assert doc is None
        assert error is not None
        assert 'pasado' in error.lower()

    def test_document_versioning(self, document_service, user_id, test_client):
        """Test automatic document versioning."""
        # Upload first version
        doc1, _ = document_service.upload_document(
            client_id=test_client.id,
            uploaded_by_id=user_id,
            file_name='estado_bancario_v1.pdf',
            file_url='/documents/estado_bancario_v1.pdf',
            document_type=DocumentType.BANK_STATEMENT,
            expiration_date=date.today() + timedelta(days=90)
        )
        assert doc1.version == 1

        # Upload second version
        doc2, _ = document_service.upload_document(
            client_id=test_client.id,
            uploaded_by_id=user_id,
            file_name='estado_bancario_v2.pdf',
            file_url='/documents/estado_bancario_v2.pdf',
            document_type=DocumentType.BANK_STATEMENT,
            expiration_date=date.today() + timedelta(days=90)
        )
        assert doc2.version == 2

    def test_document_expiration_alert_levels(self, document_service, user_id, test_client):
        """Test document expiration alert level classification."""
        # Critical: expires in 5 days
        doc_critical, _ = document_service.upload_document(
            client_id=test_client.id,
            uploaded_by_id=user_id,
            file_name='doc_critical.pdf',
            file_url='/documents/doc_critical.pdf',
            document_type=DocumentType.PASSPORT,
            expiration_date=date.today() + timedelta(days=5)
        )
        assert doc_critical.expiration_alert_level == 'critical'

        # Warning: expires in 12 days
        doc_warning, _ = document_service.upload_document(
            client_id=test_client.id,
            uploaded_by_id=user_id,
            file_name='doc_warning.pdf',
            file_url='/documents/doc_warning.pdf',
            document_type=DocumentType.PASSPORT,
            expiration_date=date.today() + timedelta(days=12)
        )
        assert doc_warning.expiration_alert_level == 'warning'

        # Notice: expires in 25 days
        doc_notice, _ = document_service.upload_document(
            client_id=test_client.id,
            uploaded_by_id=user_id,
            file_name='doc_notice.pdf',
            file_url='/documents/doc_notice.pdf',
            document_type=DocumentType.PASSPORT,
            expiration_date=date.today() + timedelta(days=25)
        )
        assert doc_notice.expiration_alert_level == 'notice'

    def test_get_expiring_documents(self, document_service, user_id, test_client):
        """Test retrieving documents expiring soon."""
        # Upload document expiring in 10 days
        document_service.upload_document(
            client_id=test_client.id,
            uploaded_by_id=user_id,
            file_name='expiring.pdf',
            file_url='/documents/expiring.pdf',
            document_type=DocumentType.PASSPORT,
            expiration_date=date.today() + timedelta(days=10)
        )

        expiring = document_service.get_expiring_documents(days=30)
        assert len(expiring) >= 1

    def test_verify_document_success(self, document_service, user_id, test_client):
        """Test successful document verification."""
        doc, _ = document_service.upload_document(
            client_id=test_client.id,
            uploaded_by_id=user_id,
            file_name='photo.jpg',
            file_url='/documents/photo.jpg',
            document_type=DocumentType.PHOTO
        )

        success, error = document_service.verify_document(doc.id, user_id)

        assert success is True
        assert error is None

    def test_get_documents_for_client(self, document_service, user_id, test_client):
        """Test retrieving all documents for a client."""
        document_service.upload_document(
            client_id=test_client.id,
            uploaded_by_id=user_id,
            file_name='doc1.pdf',
            file_url='/documents/doc1.pdf',
            document_type=DocumentType.CV
        )
        document_service.upload_document(
            client_id=test_client.id,
            uploaded_by_id=user_id,
            file_name='doc2.pdf',
            file_url='/documents/doc2.pdf',
            document_type=DocumentType.APPLICATION_FORM
        )

        docs = document_service.get_documents_for_client(test_client.id)
        assert len(docs) >= 2

    def test_document_statistics(self, document_service, user_id, test_client):
        """Test document statistics calculation."""
        document_service.upload_document(
            client_id=test_client.id,
            uploaded_by_id=user_id,
            file_name='stat_test.pdf',
            file_url='/documents/stat_test.pdf',
            document_type=DocumentType.PASSPORT,
            expiration_date=date.today() + timedelta(days=100)
        )

        stats = document_service.get_document_statistics()

        assert 'total' in stats
        assert 'by_status' in stats
        assert 'by_type' in stats
        assert stats['total'] >= 1
