import datetime
from pathlib import Path
import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.backends import default_backend
import os

keys_dir = Path(__file__).parent / "keys"

# Проверяем существование ключей
private_key_path = keys_dir / "private.pem"
public_key_path = keys_dir / "public.pem"

if not private_key_path.exists() or not public_key_path.exists():
    raise FileNotFoundError(
        "Keys not found! Please run generate_keys.py first."
    )

# Загружаем ключи
try:
    with open(private_key_path, 'rb') as f:
        private_key = serialization.load_pem_private_key(
            f.read(),
            password=None,
            backend=default_backend()
        )
    print("✅ Private key loaded successfully!")
except Exception as e:
    print(f"❌ Error loading private key: {e}")
    raise

try:
    with open(public_key_path, 'rb') as f:
        public_key = serialization.load_pem_public_key(
            f.read(),
            backend=default_backend()
        )
        public_key_der = public_key.public_bytes(
            encoding=serialization.Encoding.DER,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )
    print("✅ Public key loaded successfully!")
except Exception as e:
    print(f"❌ Error loading public key: {e}")
    raise

# Weak secrets for educational purposes
WEAK_SECRETS = [
    'secret', 'password', '123456', 'admin', 'jwt', 'token', 
    'ladybug', 'chatnoir', 'miraculous', '12345', 'qwerty',
    'letmein', 'monkey', 'dragon', 'master', 'hello',
    'freedom', 'whatever', 'abc123', 'password1'
]

def create_token(email, role, algorithm="RS256", secret=None):
    """Create JWT token with support for different algorithms"""
    payload = {
        "sub": email,
        "role": role,
        "iat": datetime.datetime.utcnow(),
        "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=8),
    }
    
    if algorithm == "HS256":
        secret = secret or WEAK_SECRETS[0]
        return jwt.encode(payload, secret, algorithm="HS256")
    else:
        return jwt.encode(payload, private_key, algorithm="RS256")

def create_weak_token(email, role, secret='secret'):
    """Create a token with a weak secret for demonstration"""
    return create_token(email, role, algorithm="HS256", secret=secret)

def decode_token(token):
    try:
        header = jwt.get_unverified_header(token)
        alg = header.get("alg")
        
        if alg == "HS256":
            # 1. Сначала пробуем слабые секреты (как было)
            for secret in WEAK_SECRETS:
                try:
                    payload = jwt.decode(token, secret, algorithms=['HS256'])
                    return payload
                except:
                    continue
            # 2. Теперь пробуем использовать публичный ключ в DER-формате как секрет
            try:
                payload = jwt.decode(token, public_key_der, algorithms=['HS256'])
                return payload
            except:
                pass
            return None
        elif alg == "RS256":
            payload = jwt.decode(token, public_key, algorithms=['RS256'])
            return payload
        else:
            return None
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None

def get_public_key_pem():
    """Get public key in PEM format"""
    return public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    ).decode('utf-8')