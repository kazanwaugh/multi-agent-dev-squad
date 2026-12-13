# Squad Workbench

Week 9 AD331 project. Three roles turn a request into a specification, Python implementation, and two pytest reports. The default token bucket demonstration works without an API key.

## Start with Docker

From the `multi-agent-dev-squad` folder:

```bash
docker compose up --build
```

Open <http://localhost:8504>. Leave that Terminal running. In a second Terminal in the same project folder, run:

```bash
docker compose exec worker python -m pytest -v
```

Use the preset request, select **Offline demo**, and click **Run squad**. It converges on iteration 1. Turn on **Inject a first-pass bug** and run again. The coder adds tokens instead of spending them. Pytest rejects the first pass, the reviewer returns the failed burst-exhaustion test, and the coder repairs the debit. Both suites must pass before the app reports convergence.

## Run locally without Docker

Python 3.11+ and uv are required. The local route is for the fixed demo only.

```bash
uv sync --locked
uv run --locked uvicorn src.app:app --port 8504
uv run --locked pytest -v
```

Linux hosts need `libseccomp.so.2` for the child filter. The Docker image includes it. To try a custom algorithm in **OpenAI live** mode, copy `.env.example` to `.env`, supply your key there, and start the Docker setup. The default model can be changed in `.env`. Live uses an API account with available credits. Offline mode uses deterministic fixtures and a feedback-triggered repair.

## Collaboration

```mermaid
flowchart TD
    U[Product request] --> S[Spec Agent]
    S --> C[Coder Agent]
    S --> P[QA Agent freezes acceptance suite]
    C --> X[Sandbox runs two pytest suites]
    P --> X
    X --> G{QA review gate}
    G -->|Both exits are 0| F[Verified output]
    G -->|Rejected before cycle 4| Q[Diagnostic feedback]
    Q --> C
    G -->|Fourth rejection| E[Maximum cycles exceeded]
```

| Artifact | Contents and recipient |
| --- | --- |
| SpecArtifact | Feature, requirements, test scenarios, and interface. Coder and QA each receive this typed artifact. |
| CodeArtifact | Implementation, coder tests, and cycle number. QA executes it alongside an independent acceptance suite. |
| QAReport | Exit-derived verdict, test counts, bounded trace, and focused feedback. The coder receives only the latest report on retry. |

The async orchestrator retains the spec, the most recent code, and the latest QA report. UI events show each stage, while model calls receive role-specific payloads without cumulative chat history. The review gate closes after both suites pass or after cycle four.

## Execution boundary

The runner uses argument-list subprocess calls, a fresh temporary directory per suite, a reduced environment, captured output, resource ceilings and a ten-second wall deadline. The static check rejects unexpected imports and common unsafe interpreter calls. The acceptance suite runs separately from coder tests. A trusted pytest hook refuses a successful verdict if tests were skipped or deselected.

In Docker, the browser app sends the artifact to a separate, read-only worker via a Unix socket. The worker has no network interface for external access, no API key, no host filesystem mount, dropped capabilities, limited resources, and temporary writable space. Its Linux child filter blocks network socket creation and selected process-control syscalls. This setup is scoped to a localhost coursework demo. Keep Docker isolation in place for live model output.

## Audit

[ai_prompt_log.md](ai_prompt_log.md) records the original prompt, saved draft excerpts, two verified weaknesses, and the changes that address them.
