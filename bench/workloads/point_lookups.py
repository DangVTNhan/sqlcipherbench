import random
from ..common.metrics import Sampler, timed_run


def run(engine, ids, n_lookups: int):
    sampler = Sampler()
    with timed_run(sampler) as t:
        for _ in range(n_lookups):
            fid = random.choice(ids)
            engine.point_lookup_by_id(fid)
    return sampler.to_metrics(t.elapsed, extra={"lookups": n_lookups})

