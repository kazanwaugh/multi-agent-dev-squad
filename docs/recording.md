# Week 9 demo walkthrough

## 0:00–0:55 · VS Code: README.md and src/schemas.py

Point to the collaboration diagram, then the three schemas.

“I’m Kazan Waugh. This is Squad Workbench. A product request goes to the Spec Agent, which defines what the feature should do. The Coder Agent receives that spec and produces Python code and tests. The QA Agent checks both the coder’s tests and a separate acceptance suite. These Pydantic schemas describe what each role hands off. The spec includes the feature name, requirements, test cases, and public interface. The code artifact holds the implementation, coder tests, and the current cycle number. The QA report carries the test status and specific failure details. When a run needs a revision, the coder gets the original spec, its last version, and the latest failure report.”

## 0:55–2:05 · VS Code: ai_prompt_log.md

Point to the initial prompt, then the two audit changes.

“The first draft used a temporary directory and a subprocess. That helped separate files for each run, but the subprocess still inherited access from its environment. In the Docker setup, the test worker has a read-only filesystem outside its temporary and socket directories, no external network, and no API key. The app talks to it through a local socket. Each suite gets a fresh temporary directory. A ten-second timeout stops a hung test process. The app can use the live model to propose code, but in this recording I’m using the offline token bucket example so I can reproduce the same behavior.

“The second issue was what a successful exit actually meant. Pytest could report a pass and a skip in the same run, and the original gate would still approve it. I added a check that makes the process fail when a test is skipped, so a green result means both suites actually ran and passed. I also froze the acceptance tests before the coder started. That way the repair can change the code, while the original acceptance checks stay the same.”

## 2:05–3:30 · Browser: clean run

Click **Run squad** with **Offline demo** selected and the bug toggle off. Point to the spec, first iteration code, then QA result.

“This is the preset request for a thread-safe token bucket. It starts with a burst of tokens, spends them as calls arrive, and refills over time. The Spec Board lists the behaviors, including what happens after the burst runs out. For example, the first two calls can use the initial burst, but the next call has to wait for a refill. There’s also a check for concurrent callers. The Coder Terminal shows the implementation and tests. Here’s the lock around refill and consumption, which keeps callers from spending the same token at the same time. The QA console shows the actual pytest output from the coder suite and the independent acceptance suite. Both returned exit code zero, so we converged in one cycle. You can see that the UI labels each suite separately, so I can tell which checks came from the coder and which came from the independent review.”

## 3:30–5:20 · Browser: injected bug and repair

Turn on **Inject a first-pass bug**. Click **Run squad**. Point to iteration 1’s failure in QA, then iteration 2’s green result. In the Coder Terminal compare the debit line in each version.

“The toggle changes the first pass to add tokens each time a request goes through. The burst test expects the third request to be rejected, but the bucket still has tokens because we added them instead of subtracting them. Here’s the failure in the actual output. The reviewer passes that failure back along with the exit code. Here’s the actual assertion showing that the bucket still allowed the request. The rest of the conversation is left out of that handoff so the coder can focus on this error. The offline coder recognizes the burst-exhaustion failure and repairs the debit while preserving the same tests. I can point to the exact line that changed. The buggy version used plus-equals, and the corrected version uses minus-equals. Here are the passing reports from iteration two. The QA stage makes that decision from the runner result. If the repair had kept failing, the orchestrator would stop after four attempts.”

## 5:20–6:00 · Second Terminal: project tests

Run this in the second Terminal from the project folder, while Docker runs in the first:

```bash
docker compose exec worker python -m pytest -v
```

Point to the passing summary.

“These project tests check the subprocess itself, strict artifact validation, early convergence and the four-cycle stop. One test also makes the runner hang and confirms it gets cut off. Another confirms a line that says tests passed can’t override a failing exit code.”
