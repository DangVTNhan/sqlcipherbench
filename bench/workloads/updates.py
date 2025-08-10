import random
from ..common.metrics import Sampler, timed_run


def run(engine, ids, n_updates: int):
    sampler = Sampler()
    with timed_run(sampler) as t:
        for _ in range(n_updates):
            fid = random.choice(ids)
            new_name = f"updated_{random.randint(0, 1_000_000)}.bin"
            engine.update_file_name(fid, new_name)
    return sampler.to_metrics(t.elapsed, extra={"updates": n_updates})

