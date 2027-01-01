"""Makes key.key once. Lose it and every uploaded file is lost, so it is never overwritten."""
from pathlib import Path

from cryptography.fernet import Fernet

path = Path(__file__).parent / "key.key"
if path.exists():
    print("key.key is already there. Nothing was changed.")
else:
    path.write_bytes(Fernet.generate_key())
    print("Made key.key. Keep it private and keep a copy.")
