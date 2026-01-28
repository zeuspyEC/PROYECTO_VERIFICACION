"""Firebase configuration and initialization - Production Ready."""
import os
import json
import glob
import base64
from pathlib import Path

# Firebase Web SDK configuration (for frontend)
FIREBASE_WEB_CONFIG = {
    'apiKey': os.getenv('FIREBASE_API_KEY', 'AIzaSyCCy1BBtH4g-4_hZ-ISGSlGtxqbBx_cknA'),
    'authDomain': os.getenv('FIREBASE_AUTH_DOMAIN', 'proyecto-verificacion-bb7b0.firebaseapp.com'),
    'projectId': os.getenv('FIREBASE_PROJECT_ID', 'proyecto-verificacion-bb7b0'),
    'storageBucket': os.getenv('FIREBASE_STORAGE_BUCKET', 'proyecto-verificacion-bb7b0.firebasestorage.app'),
    'messagingSenderId': os.getenv('FIREBASE_MESSAGING_SENDER_ID', '521851999819'),
    'appId': os.getenv('FIREBASE_APP_ID', '1:521851999819:web:549937c83670931ed11fce'),
    'measurementId': os.getenv('FIREBASE_MEASUREMENT_ID', 'G-444E2MN8X6')
}


def get_firebase_config_json():
    """Return Firebase config as JSON string for JavaScript."""
    return json.dumps(FIREBASE_WEB_CONFIG)


class FirestoreClient:
    """Firestore client wrapper for database operations - Production."""

    _instance = None
    _db = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    @property
    def db(self):
        """Initialize Firestore client with real credentials."""
        if self._db is None:
            import firebase_admin
            from firebase_admin import credentials, firestore

            cred = None

            # Method 1: Check for FIREBASE_CREDENTIALS_BASE64 (base64 encoded JSON)
            creds_b64 = os.getenv('FIREBASE_CREDENTIALS_BASE64')
            if creds_b64:
                try:
                    creds_json = base64.b64decode(creds_b64).decode('utf-8')
                    creds_dict = json.loads(creds_json)
                    cred = credentials.Certificate(creds_dict)
                    print("[Firebase] Usando credenciales desde FIREBASE_CREDENTIALS_BASE64")
                except Exception as e:
                    print(f"[Firebase] Error parsing FIREBASE_CREDENTIALS_BASE64: {e}")

            # Method 2: Check for FIREBASE_CREDENTIALS_JSON environment variable
            if not cred:
                creds_json = os.getenv('FIREBASE_CREDENTIALS_JSON')
                if creds_json:
                    try:
                        creds_dict = json.loads(creds_json)
                        cred = credentials.Certificate(creds_dict)
                        print("[Firebase] Usando credenciales desde FIREBASE_CREDENTIALS_JSON")
                    except Exception as e:
                        print(f"[Firebase] Error parsing FIREBASE_CREDENTIALS_JSON: {e}")

            # Method 2: Check for GOOGLE_APPLICATION_CREDENTIALS file path
            if not cred:
                google_creds = os.getenv('GOOGLE_APPLICATION_CREDENTIALS')
                if google_creds and Path(google_creds).exists():
                    cred = credentials.Certificate(google_creds)
                    print(f"[Firebase] Usando credenciales desde GOOGLE_APPLICATION_CREDENTIALS")

            # Method 3: Find credential file in project directory
            if not cred:
                base_dir = Path(__file__).resolve().parent.parent

                possible_paths = [
                    base_dir / 'serviceAccountKey.json',
                    base_dir / 'proyecto-verificacion-bb7b0-firebase-adminsdk-fbsvc-9253dfde7d.json',
                    Path('/app/serviceAccountKey.json'),
                    Path('/app/firebase-credentials.json'),
                ]

                # Also check for any firebase admin sdk json file
                pattern = str(base_dir / '*-firebase-adminsdk-*.json')
                possible_paths.extend([Path(p) for p in glob.glob(pattern)])

                # Check /app directory too (for Docker)
                app_pattern = '/app/*-firebase-adminsdk-*.json'
                possible_paths.extend([Path(p) for p in glob.glob(app_pattern)])

                for path in possible_paths:
                    if path.exists():
                        cred = credentials.Certificate(str(path))
                        print(f"[Firebase] Usando credenciales: {path.name}")
                        break

            if not cred:
                # List files in /app for debugging
                app_path = Path('/app')
                if app_path.exists():
                    files = list(app_path.glob('*.json'))
                    print(f"[Firebase] Archivos JSON en /app: {[f.name for f in files]}")

                raise FileNotFoundError(
                    "No se encontraron credenciales de Firebase. "
                    "Configura FIREBASE_CREDENTIALS_JSON o coloca serviceAccountKey.json en el proyecto."
                )

            if not firebase_admin._apps:
                firebase_admin.initialize_app(cred)

            self._db = firestore.client()
            print("[Firebase] Conexion a Firestore establecida")

        return self._db


def get_firestore():
    """Get Firestore client instance."""
    return FirestoreClient().db


def get_firebase_storage():
    """Get Firebase Storage bucket."""
    import firebase_admin
    from firebase_admin import storage

    # Ensure Firebase is initialized
    get_firestore()

    bucket_name = FIREBASE_WEB_CONFIG['storageBucket']
    return storage.bucket(bucket_name)


def get_firebase_auth():
    """Get Firebase Auth client."""
    import firebase_admin
    from firebase_admin import auth

    # Ensure Firebase is initialized
    get_firestore()

    return auth
