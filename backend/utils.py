# backend/utils.py
import os
from cryptography.fernet import Fernet
from dotenv import load_dotenv

# Load .env dari ROOT directory
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '..', '.env'))

FERNET_KEY = os.getenv("FERNET_KEY")
if not FERNET_KEY:
    raise EnvironmentError("FERNET_KEY not set in root .env file")

cipher_suite = Fernet(FERNET_KEY.encode())

def encrypt_password(password: str) -> str:
    """Enkripsi password (string) dan kembalikan sbg string."""
    encrypted_bytes = cipher_suite.encrypt(password.encode())
    return encrypted_bytes.decode() # Simpan sbg string

def decrypt_password(encrypted_password: str) -> str:
    """Dekripsi password (string) dan kembalikan sbg string."""
    decrypted_bytes = cipher_suite.decrypt(encrypted_password.encode())
    return decrypted_bytes.decode()
