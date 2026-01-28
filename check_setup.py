#!/usr/bin/env python
"""Script para verificar la configuracion del proyecto."""

import sys
import os
from pathlib import Path

def check_python_version():
    """Verificar version de Python."""
    print(f"Python version: {sys.version}")
    if sys.version_info < (3, 10):
        print("  WARNING: Se recomienda Python 3.10+")
        return False
    print("  OK: Version de Python correcta")
    return True

def check_dependencies():
    """Verificar dependencias instaladas."""
    required = [
        'django',
        'firebase_admin',
        'python-dotenv',
        'crispy_forms',
        'crispy_bootstrap5',
        'whitenoise',
        'gunicorn',
    ]

    optional = [
        ('fitz', 'PyMuPDF - Para extraccion de PDFs'),
    ]

    missing = []
    for pkg in required:
        try:
            __import__(pkg.replace('-', '_'))
            print(f"  OK: {pkg}")
        except ImportError:
            print(f"  FALTA: {pkg}")
            missing.append(pkg)

    print("\nDependencias opcionales:")
    for pkg, desc in optional:
        try:
            __import__(pkg)
            print(f"  OK: {desc}")
        except ImportError:
            print(f"  FALTA: {desc} (pip install PyMuPDF)")

    return len(missing) == 0

def check_firebase_credentials():
    """Verificar credenciales de Firebase."""
    base_dir = Path(__file__).parent

    cred_files = [
        'serviceAccountKey.json',
        'proyecto-verificacion-bb7b0-firebase-adminsdk-fbsvc-9253dfde7d.json',
    ]

    found = None
    for f in cred_files:
        path = base_dir / f
        if path.exists():
            found = f
            break

    if found:
        print(f"  OK: Credenciales encontradas ({found})")
        return True
    else:
        print("  ERROR: No se encontraron credenciales de Firebase")
        print("         Coloca el archivo serviceAccountKey.json en la raiz del proyecto")
        print("         El sistema NO funcionara sin credenciales reales")
        return False

def check_env_file():
    """Verificar archivo .env."""
    env_path = Path(__file__).parent / '.env'
    if env_path.exists():
        print("  OK: Archivo .env encontrado")
        return True
    else:
        print("  WARNING: No se encontro archivo .env")
        print("           Copiando de .env.example...")
        example = Path(__file__).parent / '.env.example'
        if example.exists():
            import shutil
            shutil.copy(example, env_path)
            print("  OK: Archivo .env creado")
            return True
        return False

def check_firestore_connection():
    """Verificar conexion a Firestore."""
    try:
        # Add project to path
        sys.path.insert(0, str(Path(__file__).parent))
        os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

        from config.firebase_config import get_firestore
        db = get_firestore()

        # Try to access a collection
        db.collection('_health_check').document('test').set({'check': 'ok'})
        print("  OK: Conexion a Firestore exitosa")
        return True
    except Exception as e:
        print(f"  ERROR: No se pudo conectar a Firestore: {e}")
        return False

def main():
    print("=" * 50)
    print("  VERIFICACION DE CONFIGURACION")
    print("  Immigration CRM System")
    print("=" * 50)
    print()

    results = []

    print("[1/5] Verificando Python...")
    results.append(check_python_version())
    print()

    print("[2/5] Verificando dependencias...")
    results.append(check_dependencies())
    print()

    print("[3/5] Verificando archivo .env...")
    results.append(check_env_file())
    print()

    print("[4/5] Verificando credenciales Firebase...")
    results.append(check_firebase_credentials())
    print()

    print("[5/5] Verificando conexion a Firestore...")
    results.append(check_firestore_connection())
    print()

    print("=" * 50)
    if all(results):
        print("  RESULTADO: Todo OK!")
        print("  Ejecuta: python manage.py runserver")
        print("  Abre: http://localhost:8000")
    else:
        print("  RESULTADO: Hay algunos problemas")
        print("  Revisa los mensajes anteriores")
    print("=" * 50)

if __name__ == '__main__':
    main()
