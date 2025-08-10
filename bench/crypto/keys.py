import os
import secrets
from dataclasses import dataclass
from typing import Tuple
from hashlib import pbkdf2_hmac


@dataclass
class DerivedKey:
    key: bytes
    salt: bytes


def derive_key_from_passphrase(passphrase: str, salt: bytes, iterations: int, length: int = 32) -> bytes:
    return pbkdf2_hmac('sha512', passphrase.encode('utf-8'), salt, iterations, dklen=length)


def new_master_key() -> bytes:
    return secrets.token_bytes(32)


def new_salt(n: int = 16) -> bytes:
    return secrets.token_bytes(n)

