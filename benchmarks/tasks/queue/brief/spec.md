# Agent job runner
Write `runner/queue.py` with a class `Queue(path, clock=time.time)`. State lives in one SQLite file, so work survives a crash and several `Queue` objects, in several threads or processes, can share the same file. `clock` returns seconds and is the only source of time. Python standard library only.

- `submit(kind, payload, *, key=None, priority=0, max_attempts=3, budget=None, depends_on=())` returns a job id. `payload` is JSON data. A repeated `key` returns the existing job id and changes nothing. An unknown id in `depends_on` raises `KeyError`.
- `claim(worker, lease=30, kinds=None)` returns `None` or a dict with `id`, `kind`, `payload`, `attempt` (starting at 1) and `token`. It picks the ready job with the highest priority, oldest first among equals. A job is ready when it is queued, its retry time has come and all its dependencies are done. Two workers never get the same attempt.
- A claimed job whose lease has run out (`clock() >= expiry`) counts as a failed attempt with error `"lease expired"`. It becomes claimable again at once, without retry delay, if attempts remain.
- `heartbeat(id, token, lease=30)`, `spend(id, token, tokens)`, `complete(id, token, result)` and `fail(id, token, error, retry=True)` return `True` on success. They return `False` and change nothing if the token is not that of the current, unexpired claim.
- After `fail`, the job waits `2 ** attempt` seconds before it is ready again. With `retry=False`, or when no attempts remain, it becomes `dead`.
- `spend` adds up tokens over all attempts. If the total goes above `budget`, the job becomes `dead` at once with error `"budget exceeded"`, and `spend` returns `False`. The total still includes that spending.
- When a job becomes `dead` or `cancelled`, every job that depends on it, directly or indirectly, and is still queued becomes `cancelled`.
- `cancel(id)` cancels a queued or running job and returns `True`, or returns `False` if it has already finished.
- `status(id)` returns a dict with `state` (`queued`, `running`, `done`, `dead` or `cancelled`), `attempts`, `tokens`, `result` and `error`. An expired lease must already show its effect here. An unknown id raises `KeyError`.
- Submitting a job that depends on a dead or cancelled job creates it as `cancelled`.
