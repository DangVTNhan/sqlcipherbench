import random
from ..common.metrics import Sampler, timed_run


def run(engine, owner_ids, n_queries: int, limit: int = 50):
    sampler = Sampler()
    with timed_run(sampler) as t:
        for _ in range(n_queries):
            owner = random.choice(owner_ids)
            engine.range_query_by_owner(owner, limit=limit)
    return sampler.to_metrics(t.elapsed, extra={"queries": n_queries, "limit": limit})

