# Technical guide · CausalIQ 3.0.1

See the [quick start](../README.md) and [dataset setup](../data/README.md). Run commands from the repository root.

For manual setup from PowerShell in the extracted directory run these commands.

    py -3.11 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe prepare_data.py
    .\.venv\Scripts\python.exe launch.py --groq

Use python launch.py without the flag for local startup. Linux and macOS users can install requirements.txt in a Python 3.12 virtual environment. The optional dialog requires Tk. The browser UI is prebuilt. After editing main.jsx use npm ci and npm run build.

## Try it

- Start with “Which campaign improved conversion significantly?” Check the result mode, number of requests, token count and execution trace. A selected provider alone does not confirm a live run.
- Ask “Compare campaign significance, profitability and targeting at 30% reach with a $700 budget, $1 per email and 40% margin.” Expect estimated losses of $484.45 for A and $581.16 for B. Look for the coverage check and the separate statistical findings.
- Tick Compare with selected run and ask “What if the cost per email is $0.05?” Compare the changes and export the HTML report. Open it in a browser and print to PDF if needed. JSON exports preserve the underlying data and trace.
- In Model comparison switch campaigns and change the reference between Random and Purchase. The slider moves the inspection point on the chart. The bootstrap table always evaluates 30% reach. Review the confidence interval before preferring any point estimate.
- In Experiment lab change the detectable lift to see the sample size change. Evaluation separates application usage from offline benchmark results.

## Design

```mermaid
flowchart TD
 A[React question and settings] --> B[FastAPI validation and linked context]
 B --> C[LangGraph planner]
 C --> D{Choose next tool}
 D --> E[Groq structured action or local rules]
 E --> F[Check prerequisites and execute Python tools]
 F --> G{Evidence complete?}
 G -->|No| D
 G -->|Yes| H[Check outputs and assemble report]
 H --> I[Optional Groq commentary]
 I --> J[SQLite review and export]
```

- settings.py centralizes the port, model, context length, allowed reach levels and call budget. The environment can set CAUSAL_PORT, GROQ_MODEL and GROQ_API_KEY. The default model is openai/gpt-oss-20b.
- app.py serves FastAPI, local assets, the SQLite history, reviews and HTML reports. Open /docs for the HTTP API. parameters.py handles labeled amounts, margins, reach and relative budget changes. Explicit values override GUI defaults for that run and update the displayed settings. Use full dollar amounts, one scenario per question and reach of 10, 20, 30, 50, 70 or 100 percent. Free-form amounts outside the supported syntax can be missed. Check the actual settings in the answer.
- agent.py uses LangGraph nodes and conditional edges. In local mode English rules choose actions. In online mode JSON schema limits the model to approved actions. For recognized multi-part questions the controller checks coverage. Predefined dependencies, conditional break-even checks and a completion rule can save model calls. These constraints do not capture every possible phrasing. An unrelated question should be declined.
- Up to four linked turns supply prior questions, settings, reach and tool names to Groq. The local route uses the nearest linked turn for supported continuations. No raw customer records go to Groq. Online mode sends questions, linked context, settings and aggregate evidence. Optional commentary sends report sections. Review provider charges and avoid confidential inputs.
- The application compares each tool result with the deterministic calculation before review. This is a consistency check using the same functions. A shared formula error could survive it. A verification failure blocks approval. Optional Groq commentary is separately labeled and filtered for numeric figures. It still needs human interpretation. Approval changes only local status.
- provider.py handles provider credentials, model checks and sanitized diagnostics. A short HTTP 429 delay may be retried once per routing step within a five-request budget. Longer delays or failures cause labeled local fallback. Reported tokens include successful model responses with usage data. Live_Check.bat spaces questions and resumes unfinished work later. No provider key is bundled.

## Analytics

The 2008 Hillstrom MineThatData experiment assigned 64,000 customers to men's merchandise email (A), women's merchandise email (B) or no email. These labels describe offers. The observed outcomes cover two weeks. Required fields, binary flags, nonnegative amounts and expected group proportions are checked. Customer identifiers are unavailable for duplicate detection. Historical channel breakdowns are exploratory.

Original description https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html

Compressed data mirror https://github.com/maks-sh/scikit-uplift-data/releases/download/hillstrom-v1/hillstorm_no_indices.csv.gz

SHA256 bab6578f60db5d792f1c2372c502f029152a5249cf5ea84390f3b7f885d7234f. Review redistribution terms before making the dataset public. Frontend notices are in notices/.

analytics_engine.py uses DuckDB aggregates, two-sided pooled proportion tests and unpooled Wald intervals with Bonferroni adjustment for three comparisons. Group A includes 267 buyers among 21,307 people. Control includes 122 among 21,306. The simulator uses mean spend differences, assumed margin and delivery cost. It caps random outreach at 64,000 contacts and uses conservative normal intervals for the mean spend difference. These ranges do not cover future drift, margins, costs or model selection. Power planning assumes equal group sizes, positive lifts, two-sided normal tests and family error rate 5%.

modeling.py compares logistic and XGBoost S-learners and T-learners against a purchase-probability ranking and the expected random policy. It uses pre-treatment predictors and the same assignment-stratified 60/40 split within each campaign versus control. S fits one model with assignment interactions. T fits separate response models. Purchase uses the treated logistic prediction. Targeting and Model comparison share logistic scoring. A holdout policy gain is estimated by averaging selected indicators times signed purchase outcomes weighted by inverse assignment probability (2), scaled to 1,000 eligible customers. Random value is the full estimate times the selected fraction.

AUUC here integrates the cumulative incremental purchases per 1,000 over reach from zero to one. Qini is this area minus the area under the random line. This is an unnormalized area convention. The table uses 2,000 paired empirical bootstrap resamples of held-out contributions at fixed 30% reach. It omits model fitting and cutoff uncertainty. Intervals are pointwise and exploratory. Comparing several models on the same holdout creates selection risk. Confirm a chosen strategy on fresh data.

## Reproduce checks

    python -m unittest -v
    python benchmark.py

The local benchmark contains 90 authored routing examples, 10 simulated failure checks and 12 additional workflow cases. It checks execution paths, not generalization to unseen questions or the truth of every statement. The Evaluation page shows the bundled snapshot until regenerated. It also monitors the most recent 50 runs in this installation.

Live_Check.bat requires a running Groq-enabled server and explicit RUN confirmation. It submits up to 12 questions with up to five provider requests each, including retries. It writes live_results_v3.json after each attempt, skips completed questions for this model and dataset and pauses on provider fallback. A pass requires expected evidence, live selection, usage and a verification check. Rerun after quota recovery. Archive the file before a clean comparison.

Optional UI test: install playwright, run python -m playwright install chromium then python smoke.py. CHROME can specify a browser executable. The test starts an isolated server with temporary history. After preparing the dataset, Docker users can run docker build -t causaliq . then docker run --rm -p 127.0.0.1:8767:8767 causaliq. Container history is ephemeral. This is a local single-user app without authentication. Keep it bound to localhost.


Docker execution has not been verified. The image includes the locally prepared dataset. Keep that image private.
