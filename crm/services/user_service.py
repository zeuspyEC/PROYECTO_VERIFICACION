"""User management service with Firebase integration."""
import uuid
import hashlib
from datetime import datetime
from typing import Optional, Tuple, List

from config.firebase_config import get_firestore


class UserService:
    """Service for managing users in Firestore."""

    COLLECTION = 'users'

    def __init__(self):
        self.db = get_firestore()

    def hash_password(self, password: str) -> str:
        """Hash password using SHA-256."""
        return hashlib.sha256(password.encode()).hexdigest()

    def verify_password(self, password: str, hashed: str) -> bool:
        """Verify password against hash."""
        return self.hash_password(password) == hashed

    def create_user(
        self,
        email: str,
        password: str,
        first_name: str,
        last_name: str,
        role: str = 'agent'
    ) -> Tuple[Optional[dict], Optional[str]]:
        """
        Create a new user.

        Returns:
            Tuple of (user_dict, error_message)
        """
        # Check if email already exists
        existing = self.find_by_email(email)
        if existing:
            return None, "El email ya está registrado"

        user_id = str(uuid.uuid4())
        now = datetime.now()

        user_data = {
            'id': user_id,
            'email': email.lower(),
            'password_hash': self.hash_password(password),
            'first_name': first_name,
            'last_name': last_name,
            'role': role,  # admin, agent, uploader, reviewer, scheduler
            'is_active': True,
            'created_at': now.isoformat(),
            'last_login': None
        }

        self.db.collection(self.COLLECTION).document(user_id).set(user_data)

        # Remove password hash from returned data
        user_data.pop('password_hash', None)
        return user_data, None

    def authenticate(self, email: str, password: str) -> Tuple[Optional[dict], Optional[str]]:
        """
        Authenticate user with email and password.

        Returns:
            Tuple of (user_dict, error_message)
        """
        user = self.find_by_email(email)
        if not user:
            return None, "Email o contraseña incorrectos"

        if not user.get('is_active', True):
            return None, "Usuario desactivado"

        stored_hash = user.get('password_hash', '')
        if not self.verify_password(password, stored_hash):
            return None, "Email o contraseña incorrectos"

        # Update last login
        self.db.collection(self.COLLECTION).document(user['id']).update({
            'last_login': datetime.now().isoformat()
        })

        # Remove password hash from returned data
        user.pop('password_hash', None)
        return user, None

    def find_by_email(self, email: str) -> Optional[dict]:
        """Find user by email."""
        results = self.db.collection(self.COLLECTION).where(
            'email', '==', email.lower()
        ).get()

        for doc in results:
            return doc.to_dict()
        return None

    def get_user(self, user_id: str) -> Optional[dict]:
        """Get user by ID."""
        doc = self.db.collection(self.COLLECTION).document(user_id).get()
        if doc.exists:
            data = doc.to_dict()
            data.pop('password_hash', None)
            return data
        return None

    def get_all_users(self) -> List[dict]:
        """Get all users."""
        results = self.db.collection(self.COLLECTION).get()
        users = []
        for doc in results:
            data = doc.to_dict()
            data.pop('password_hash', None)
            users.append(data)
        return users

    def update_user(self, user_id: str, **updates) -> Tuple[bool, Optional[str]]:
        """Update user data."""
        user = self.get_user(user_id)
        if not user:
            return False, "Usuario no encontrado"

        # Don't allow updating certain fields
        updates.pop('password_hash', None)
        updates.pop('id', None)
        updates.pop('email', None)  # Email changes need special handling

        if updates:
            self.db.collection(self.COLLECTION).document(user_id).update(updates)

        return True, None

    def change_password(self, user_id: str, old_password: str, new_password: str) -> Tuple[bool, Optional[str]]:
        """Change user password."""
        doc = self.db.collection(self.COLLECTION).document(user_id).get()
        if not doc.exists:
            return False, "Usuario no encontrado"

        user = doc.to_dict()
        if not self.verify_password(old_password, user.get('password_hash', '')):
            return False, "Contraseña actual incorrecta"

        self.db.collection(self.COLLECTION).document(user_id).update({
            'password_hash': self.hash_password(new_password)
        })

        return True, None

    def create_default_users(self) -> List[dict]:
        """
        Create default test users if they don't exist.

        Returns list of created users.
        """
        default_users = [
            {
                'email': 'admin@agencia.com',
                'password': 'Admin123!',
                'first_name': 'Admin',
                'last_name': 'Sistema',
                'role': 'admin'
            },
            {
                'email': 'cargador@agencia.com',
                'password': 'Cargador123!',
                'first_name': 'Carlos',
                'last_name': 'Cargador',
                'role': 'uploader'
            },
            {
                'email': 'revisor@agencia.com',
                'password': 'Revisor123!',
                'first_name': 'Rosa',
                'last_name': 'Revisor',
                'role': 'reviewer'
            },
            {
                'email': 'agendador@agencia.com',
                'password': 'Agendador123!',
                'first_name': 'Ana',
                'last_name': 'Agendador',
                'role': 'scheduler'
            },
            {
                'email': 'agente@agencia.com',
                'password': 'Agente123!',
                'first_name': 'Juan',
                'last_name': 'Agente',
                'role': 'agent'
            }
        ]

        created = []
        for user_data in default_users:
            existing = self.find_by_email(user_data['email'])
            if not existing:
                user, error = self.create_user(
                    email=user_data['email'],
                    password=user_data['password'],
                    first_name=user_data['first_name'],
                    last_name=user_data['last_name'],
                    role=user_data['role']
                )
                if user:
                    created.append({
                        'email': user_data['email'],
                        'password': user_data['password'],
                        'role': user_data['role']
                    })

        return created
