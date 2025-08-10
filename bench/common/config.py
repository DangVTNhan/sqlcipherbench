import os
from dataclasses import dataclass, field


@dataclass
class Pragmas:
    journal_mode: str = "WAL"
    synchronous: str = "FULL"
    wal_autocheckpoint: int = 1000  # pages
    cache_size_pages: int = -200000  # default for 1KB pages; engines may override


@dataclass
class Config:
    db_dir: str = os.path.abspath("./databases")
    results_dir: str = os.path.abspath("./results")
    random_seed: int = 42
    pragmas: Pragmas = field(default_factory=Pragmas)
    kdf_iterations: int = 256_000


CONFIG = Config()

