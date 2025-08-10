import os
import uuid
import secrets
import random
from typing import Iterator, Tuple
from .config import CONFIG

random.seed(CONFIG.random_seed)


def gen_file_rows(n: int, owners: int = 1000) -> Iterator[Tuple[str, str, bytes, str]]:
    owner_ids = [str(uuid.uuid4()) for _ in range(owners)]
    for i in range(n):
        file_id = str(uuid.uuid4())
        name = f"file_{i:08d}.bin"
        dec_key = secrets.token_bytes(32)
        belong_to = random.choice(owner_ids)
        yield (file_id, name, dec_key, belong_to)

