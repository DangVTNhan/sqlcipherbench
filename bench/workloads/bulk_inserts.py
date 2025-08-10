from ..common.data_gen import gen_file_rows
from ..common.metrics import Sampler, timed_run


def run(engine, n_rows: int, batch_size: int = 1000):
    sampler = Sampler()
    with timed_run(sampler) as t:
        engine.bulk_insert_files(gen_file_rows(n_rows), batch_size=batch_size)
    return sampler.to_metrics(t.elapsed, extra={"rows": n_rows, "batch_size": batch_size})

