# CausalIQ

[![Offline checks](https://github.com/Rahil97-air/CausalIQ/actions/workflows/checks.yml/badge.svg?branch=main)](https://github.com/Rahil97-air/CausalIQ/actions/workflows/checks.yml)

**Which email campaign should we pilot, and who should receive it?** CausalIQ uses a randomized experiment with 64,000 customers to answer the first question and test how much evidence supports the second.

Campaign A increased conversion by **0.681 percentage points** versus no email. That finding alone leaves two decisions open. Does the extra revenue cover the delivery cost? Can a model reliably improve on random outreach?

![Campaign conversion dashboard](docs/images/overview.png)

## A decision that changes with cost

At a fixed $700 budget and 40% gross margin, reducing the cost per email changes both the number of contacts and the estimated net contribution.

| Cost per email | Contacts | Campaign A | Campaign B | Suggested action |
|---|---:|---:|---:|---|
| $1.00 | 700 | −$484.45 | −$581.16 | Hold both campaigns |
| $0.05 | 14,000 | $3,611.03 | $1,676.71 | Pilot A on a small scale |

These are estimates for random outreach to a similar audience. At the lower cost, A's estimated range stays positive while B's includes a loss. No campaign was sent. [See the scenario comparison](docs/images/scenario.png).

## Run locally

**Windows** — Extract the project and double-click **Start_CausalIQ.bat** with 64-bit Python 3.11 or 3.12 installed. Choose **Use local mode** to try the full statistical workflow without an API key. The first launch installs dependencies and downloads the [verified dataset](data/README.md).

**Linux or macOS** — From the repository root with Python 3.12 installed, run

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python prepare_data.py
python launch.py
```

Open [CausalIQ](http://127.0.0.1:8767) and select **AI analyst**. The React frontend is prebuilt. Keep the terminal open. Stop the server with Ctrl+C.

## Try the two-minute demo

1. Ask “Compare campaign significance, profitability and targeting at 30% reach with a $700 budget, $1 per email and 40% margin.”
2. Expand **Execution trace** to see how the workflow gathered evidence. Check the recommendation against the estimates above.
3. Enable **Compare with selected run** and ask “What if the cost per email is $0.05?” Check the change in estimated profit for each campaign.
4. Open **Model comparison** and compare the 30% reach intervals with zero. A higher ranking score alone is insufficient to justify deployment.

![Model comparison and holdout intervals](docs/images/models.png)

## How the agent works

LangGraph coordinates a bounded set of analytical tools. Optional Groq routing selects structured actions. Local rules handle offline requests and provider failures. Python enforces dependencies, checks coverage and reruns calculations before presenting a report for human review. A review records a local decision only.

| Concern | Implementation |
|---|---|
| Workflow and tool selection | [agent.py](agent.py), [provider.py](provider.py) |
| Natural-language settings and follow-ups | [parameters.py](parameters.py), [app.py](app.py) |
| DuckDB aggregation, experiments and net contribution | [analytics_engine.py](analytics_engine.py) |
| Uplift models, paired bootstrap and power | [modeling.py](modeling.py) |
| React interface and local history | [main.jsx](main.jsx), FastAPI and SQLite |
| Tests and evaluation | [tests](tests), [benchmark.py](benchmark.py), [live_check.py](live_check.py) |

## Evidence and limits

- **28 automated tests** and **112 offline regression cases** passed locally. The offline benchmark includes simulated provider failures.
- **12 of 12 predefined live workflow checks** passed in one V3 run. Median latency was 2.36 seconds. The V3.0.1 queue fix received a separate live check. [Evaluation details and reproduction](docs/evaluation.md).
- At 30% reach, all five targeting strategies in both campaigns had paired intervals that included zero versus random outreach. A new randomized pilot would help resolve the uncertainty.
- The application is a single-user research demo. It has no user authentication. Bind it to localhost and keep confidential inputs out of Groq requests. No API key is required for local analysis.

See the [technical guide](docs/guide.md) for the architecture, statistical assumptions, tool constraints, privacy and Docker setup. The [dataset notes](data/README.md) link to the original experiment. Frontend dependency notices are in [notices](notices).
