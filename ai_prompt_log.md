# AI prompt and verification log

## Initial prompt

> Build a Python FastAPI workbench with separate Product Spec, Coder, and QA agents. Use strict Pydantic artifacts and a maximum of four refinement cycles. Run real pytest in a fresh temporary directory and use its exit code as the approval gate. Provide a reproducible Token Bucket demo with an optional first-pass defect, and a Docker deployment with an optional live model path. Show specs, code, tests, and QA output as the run progresses.

## Initial generated output

The first pass established the role adapters, strict artifact types, a bounded async orchestrator, and a temporary-directory pytest subprocess. See [initial review excerpts](audit/initial_draft.py.txt). The first pass already passed an argument list with `shell=False`, kept the most recent artifacts only, and based QA on a physical exit code.

## Audit and fixes

### Temporary directories leave network and process permissions intact

The original child runner cleaned the environment and limited resources but inherited the host's network and filesystem permissions. A temp directory sets the working directory. Isolation for live output requires a separate worker boundary.

```diff
+ worker: network_mode: none, read_only: true, cap_drop: [ALL]
+ app-to-worker transport: Unix socket, no host directories mounted
+ child: block socket creation, new process execution, and signal syscalls
  pytest.main(...)
```

The Docker worker runs as a non-root user and receives no API key. The app refuses live mode unless the worker socket and API key are present. Local offline execution uses only fixed project fixtures.

### A green pytest exit can include skipped tests

A suite with one pass and additional skips can exit zero. The original gate would count that run as a verified pass. A trusted pytest hook now requires at least one pass and fails the process on skips, expected failures, unexpected passes, or deselections. The reviewer still gates on the resulting physical process status.

```diff
- pytest.main(args)
+ pytest.main(args, plugins=[RequireExecutedTests()])
+ # The hook changes a green exit to TESTS_FAILED when coverage was skipped.
```

A separately authored acceptance suite runs in its own subprocess and does not change across retries. The iteration tests check that an unsuccessful exit cannot be overridden by stdout claiming success and that the fourth rejection ends the run.

## Verification

Run `uv run --locked pytest -v` or, from Docker, `docker compose exec worker python -m pytest -v`. The tests exercise real execution, assertion capture, a timeout, schema rejection, successful convergence, an injected defect and repair, and the four-cycle stop.
