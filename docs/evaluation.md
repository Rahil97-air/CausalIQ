# Evaluation record

## What passed

| Check | Result | Scope |
|---|---:|---|
| Python tests | 28/28 | API, linked context, statistical checks, review, export and simulated routing |
| Offline regression | 112/112 | 90 authored cases, 10 simulated failures and 12 additional workflow cases |
| Live V3 workflow | 12/12 | First recorded attempts on predefined prompts, Groq openai/gpt-oss-20b |
| Live V3.0.1 follow-up | 1/1 | Completed sensitivity analysis removed from the pending queue |

The live suite ran before the queue fix. Across 12 questions it used 16 provider calls and 9,851 reported tokens. Median response time was 2.36 seconds, mean 3.82 seconds and maximum 11.89 seconds, excluding pauses. No fallback or retry was logged.

Groq explicitly selected every required action for 10 questions. On the combined significance, profitability and targeting question and the comparison at 50% reach, the workflow supplied the experiment step. The live check accepts extra actions. It requires a live response with token usage, at least one required action selected by the model, all required evidence present, correct decline behavior, no warnings and successful consistency checks. Reusing calculation functions can miss shared errors. These observations do not establish general LLM accuracy.

## Reproduce locally

After setup, run in the activated environment.

```bash
python -m unittest -v
python benchmark.py
```

The second command refreshes benchmark.json including machine-specific timings. The GitHub workflow installs dependencies, fetches verified data and runs these checks without calling Groq. The external data mirror must be reachable during setup.

For optional live evaluation, start the server with a Groq key and run Live_Check.bat or `python live_check.py` in a second terminal. Review the request limit and possible charges before typing RUN. The script waits 65 seconds between prompts and saves completed attempts locally. Keep the raw results and SQLite database private.

## Statistical interpretation

At 30% reach the highest estimated gain over random was 1.15 additional purchases per 1,000 eligible customers for purchase ranking in A and 1.09 for logistic T in B. Their paired 95% intervals were −0.35 to 2.73 and −0.23 to 2.45 respectively. The holdouts included only 166 and 139 buyers. The bootstrap treats fitted models and score cutoffs as fixed.

XGBoost S had the highest observed Qini across the full reach curve for each campaign. That measure answers a different question from the gain at a particular contact limit. Validate any selected policy on new randomized data before deployment.
