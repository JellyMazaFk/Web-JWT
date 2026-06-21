# generate_keys.py
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.backends import default_backend
from pathlib import Path

def generate_rsa_keys():
    """Generate RSA key pair and save to files"""
    keys_dir = Path("keys")
    keys_dir.mkdir(exist_ok=True)
    
    private_key_path = keys_dir / "private.pem"
    public_key_path = keys_dir / "public.pem"
    
    # Генерируем новую пару ключей RSA
    print("🔑 Generating RSA keys...")
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048,
        backend=default_backend()
    )
    public_key = private_key.public_key()
    
    # Сохраняем приватный ключ в формате PEM
    with open(private_key_path, 'wb') as f:
        f.write(private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption()
        ))
    print(f"✅ Private key saved to: {private_key_path}")
    
    # Сохраняем публичный ключ в формате PEM
    with open(public_key_path, 'wb') as f:
        f.write(public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        ))
    print(f"✅ Public key saved to: {public_key_path}")
    
    print("✅ RSA keys generated successfully!")

if __name__ == "__main__":
    generate_rsa_keys()