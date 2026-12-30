import React, { useState as use, useEffect } from "react";
import { createRoot } from "react-dom/client";
import {
  Gauge,
  GitCompareArrows,
  ChartNoAxesCombined,
  LayoutDashboard,
  Sparkles,
  FlaskConical,
  Users,
  SlidersHorizontal,
  Activity,
  ArrowUpRight,
  Database,
  ArrowRight,
  Download,
} from "lucide-react";
const pages = [
  "Overview",
  "AI analyst",
  "Experiment lab",
  "Targeting",
  "Simulator",
  "Run history",
  "Model comparison",
  "Evaluation",
];
const icons = [
  LayoutDashboard,
  Sparkles,
  FlaskConical,
  Users,
  SlidersHorizontal,
  Activity,
  GitCompareArrows,
  Gauge,
];
const labels = { Control: "No email", A: "Campaign A", B: "Campaign B" };
const colors = { Control: "#a5b2c4", A: "#0a8275", B: "#7562cb" };
const questions = [
  "Which campaign improved conversion?",
  "Compare campaign significance, profitability and targeting at 30% reach with a $700 budget.",
  "Compare targeting strategies at 30% reach",
  "Is the campaign profitable?",
  "Check data quality",
  "Compare XGBoost and logistic models by Qini for both campaigns",
];
const fmt = (n) => n.toLocaleString("en-US"),
  pct = (n) => (n * 100).toFixed(2) + "%",
  cash = (n) =>
    n.toLocaleString("en-US", { style: "currency", currency: "USD" }),
  pp = (n) => (100 * n).toFixed(3) + " pp";
async function api(path, body) {
  const r = await fetch(
    "/api/" + path,
    body
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        }
      : {},
  );
  if (r.status === 400) throw Error("Remove the API key from your question.");
  if (r.status === 422) {
    const detail = (await r.json()).detail;
    throw Error(
      typeof detail === "string"
        ? detail
        : "Check the entered amounts and limits.",
    );
  }
  if (!r.ok)
    throw Error(
      r.status === 422
        ? "Check your inputs. Use up to two decimal places for dollar amounts."
        : "Request failed. Refresh and try again.",
    );
  return r.json();
}
function Table({ heads, rows }) {
  return (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            {heads.map((h) => (
              <th key={h}>{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={i}>
              {row.map((s, j) => (
                <td key={j}>{s}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
function Export({ data }) {
  return (
    <a
      download="CausalIQ-report.json"
      href={
        "data:application/json;charset=utf-8," +
        encodeURIComponent(JSON.stringify(data, null, 2))
      }
    >
      <Download size={15} /> Export JSON
    </a>
  );
}
function Design() {
  const [params, update] = use({
      baseline: 0.57,
      lift: 0.3,
      power: 80,
      comparisons: 3,
      size: 21306,
    }),
    [result, show] = use(null);
  useEffect(() => {
    let live = true;
    const t = setTimeout(
      () =>
        api("design?" + new URLSearchParams(params))
          .then((x) => live && show(x))
          .catch(() => live && show(null)),
      160,
    );
    return () => {
      live = false;
      clearTimeout(t);
    };
  }, [JSON.stringify(params)]);
  return (
    <article>
      <small>PLAN A NEW EXPERIMENT</small>
      <h2>How many customers will we need?</h2>
      <div className="inputs">
        {Object.entries({
          baseline: "Baseline (%)",
          lift: "Detectable lift (pp)",
          power: "Power (%)",
          comparisons: "Comparisons",
          size: "Planned per arm",
        }).map(([k, v]) => (
          <label key={k}>
            {v}
            <input
              type="number"
              step={["size", "comparisons", "power"].includes(k) ? 1 : 0.01}
              value={params[k]}
              onChange={(e) => update({ ...params, [k]: e.target.value })}
            />
          </label>
        ))}
      </div>
      {result ? (
        <div className="note">
          <b>{fmt(result.per_arm)} customers per arm</b> for {params.power}%
          target power. At {fmt(+params.size)} per arm, projected power is{" "}
          {pct(result.power)}.
        </div>
      ) : (
        <p>Use positive rates below 100%, 50–99% power and 1–3 comparisons.</p>
      )}
      <span>
        Two-sided normal approximation · Equal group sizes · Family error rate
        5%. These are planning assumptions.
      </span>
    </article>
  );
}
const palette = ["#087d71", "#6850bc", "#dc7028", "#3771ac", "#aa4772"];
function Models() {
  const [models, setModels] = use(),
    [ix, choose] = use(0),
    [ref, setRef] = use("Random"),
    [active, toggle] = use([0, 1, 2, 3, 4]),
    [pos, hover] = use(6);
  useEffect(() => {
    api("models")
      .then(setModels)
      .catch(() => setModels(false));
  }, []);
  if (!models)
    return (
      <article>
        {models === false
          ? "Could not load models. Check the terminal."
          : "Fitting campaign models and resampling the holdout…"}
      </article>
    );
  const x = models[ix],
    max = Math.ceil(Math.max(...x.models.flatMap((m) => m.points))),
    min = Math.floor(Math.min(0, ...x.models.flatMap((m) => m.points))),
    gx = (i) => 42 + i * 31,
    gy = (y) => 215 - ((y - min) * 195) / (max - min);
  return (
    <>
      <article>
        <div className="row">
          <h2>Cumulative incremental purchases</h2>
          <select
            aria-label="Model campaign"
            value={ix}
            onChange={(e) => choose(+e.target.value)}
          >
            <option value="0">Campaign A</option>
            <option value="1">Campaign B</option>
          </select>
        </div>
        <p>
          Per 1,000 eligible customers · {fmt(x.n)} held out · {x.buyers}{" "}
          buyers. Select a ranking to show or hide it.
        </p>
        <div className="chips">
          {x.models.map((m, i) => (
            <button
              key={m.name}
              aria-pressed={active.includes(i)}
              style={{
                color: palette[i],
                borderColor: palette[i],
                opacity: active.includes(i) ? 1 : 0.48,
              }}
              onClick={() =>
                toggle(
                  active.includes(i)
                    ? active.filter((n) => n !== i)
                    : [...active, i],
                )
              }
            >
              {m.name}
            </button>
          ))}
        </div>
        <svg
          className="plot"
          viewBox="0 0 700 250"
          role="img"
          aria-label="Gain by percent contacted"
          onPointerMove={(e) => {
            let b = e.currentTarget.getBoundingClientRect();
            hover(
              Math.max(
                0,
                Math.min(
                  20,
                  Math.round(
                    (((e.clientX - b.left) * 700) / b.width - 42) / 31,
                  ),
                ),
              ),
            );
          }}
        >
          {Array.from({ length: 6 }, (_, i) => min + ((max - min) * i) / 5).map(
            (y) => (
              <g key={y}>
                <line x1="42" y1={gy(y)} x2="662" y2={gy(y)} stroke="#dfe7ee" />
                <text x="5" y={gy(y) + 4}>
                  {y.toFixed(1)}
                </text>
              </g>
            ),
          )}
          {[0, 4, 8, 12, 16, 20].map((i) => (
            <text x={gx(i)} y="239" key={i} textAnchor="middle">
              {i * 5}%
            </text>
          ))}
          <line
            x1="42"
            x2="662"
            y1={gy(0)}
            y2={gy(x.full)}
            stroke="#748395"
            strokeWidth="2"
            strokeDasharray="6 5"
          />
          <line
            x1={gx(pos)}
            x2={gx(pos)}
            y1="20"
            y2="215"
            stroke="#243b56"
            strokeDasharray="2 2"
          />
          {x.models.map(
            (m, i) =>
              active.includes(i) && (
                <g key={i}>
                  <polyline
                    fill="none"
                    strokeWidth="2.3"
                    stroke={palette[i]}
                    points={m.points
                      .map((v, j) => gx(j) + "," + gy(v))
                      .join(" ")}
                  />
                  <circle
                    cx={gx(pos)}
                    cy={gy(m.points[pos])}
                    r="4"
                    fill={palette[i]}
                  />
                </g>
              ),
          )}
        </svg>
        <div className="chips">
          <b>{pos * 5}% reach</b>
          <span>Random {((x.full * pos) / 20).toFixed(2)}</span>
          {x.models.map(
            (m, i) =>
              active.includes(i) && (
                <b key={i} style={{ color: palette[i] }}>
                  {m.name} {m.points[pos].toFixed(2)}
                </b>
              ),
          )}
        </div>
        <input
          aria-label="Inspect reach"
          type="range"
          min="0"
          max="20"
          value={pos}
          onChange={(e) => hover(+e.target.value)}
        />
      </article>
      <article>
        <div className="row">
          <h2>Holdout comparison at 30% reach</h2>
          <select
            aria-label="Baseline"
            value={ref}
            onChange={(e) => setRef(e.target.value)}
          >
            <option>Random</option>
            <option>Purchase</option>
          </select>
        </div>
        <Table
          heads={[
            "Ranking",
            "AUUC",
            "Qini",
            "Gain vs " + ref,
            "95% paired interval",
          ]}
          rows={x.models.map((m) => [
            m.name,
            m.auuc.toFixed(3),
            m.qini.toFixed(3),
            m[ref === "Random" ? "gain" : "versus_purchase"].toFixed(2),
            m[ref === "Random" ? "ci" : "paired"]
              .map((n) => n.toFixed(2))
              .join(" to "),
          ])}
        />
        <p>
          AUUC integrates cumulative gain across all reach levels. Qini
          subtracts the random line’s area. The last two columns compare
          incremental purchases per 1,000 at 30% reach.
        </p>
        <div className="note">
          An interval containing zero leaves the advantage uncertain. The 2,000
          paired bootstrap samples use fixed scores and cutoffs. Confirm any
          selected strategy on fresh data.
        </div>
        <span>
          S uses one model with assignment interactions. T fits separate models
          for each group. Purchase ranks by predicted purchase probability under
          email.
        </span>
      </article>
    </>
  );
}
function Evaluation({ runs }) {
  const [b, setB] = use(),
    [filter, change] = use("all");
  useEffect(() => {
    api("benchmark")
      .then(setB)
      .catch(() => setB(false));
  }, []);
  const live = runs.filter((x) => x.calls > 0),
    fallback = live.filter((x) => x.mode === "Local fallback");
  return (
    <>
      <article>
        <div className="row">
          <h2>Recent application runs</h2>
          <Export data={runs} />
        </div>
        <p>
          Up to 50 recent runs on this machine. Monitoring includes local and
          provider requests.
        </p>
        <div className="metrics">
          {[
            ["Groq runs attempted", live.length],
            ["Local fallbacks", fallback.length],
            ["Reported tokens", fmt(live.reduce((t, x) => t + x.tokens, 0))],
            [
              "Mean Groq run time",
              live.length
                ? (
                    live.reduce((t, x) => t + x.elapsed, 0) /
                    live.length /
                    1000
                  ).toFixed(2) + "s"
                : "—",
            ],
          ].map(([k, v]) => (
            <div key={k}>
              <small>{k}</small>
              <strong>{v}</strong>
            </div>
          ))}
        </div>
        {runs.length > 0 ? (
          <Table
            heads={["Question", "Mode", "Requests", "Tokens", "Time", "Review"]}
            rows={runs
              .slice(0, 10)
              .map((x) => [
                x.question.slice(0, 42),
                x.mode,
                x.calls,
                x.tokens,
                x.elapsed + " ms",
                x.status,
              ])}
          />
        ) : (
          <p>Run a question in AI analyst to see timings here.</p>
        )}
      </article>
      <article>
        <div className="row">
          <h2>Offline regression checks</h2>
          {b && <Export data={b} />}
        </div>
        {b ? (
          <>
            <strong>
              {b.passed} / {b.total} passed
            </strong>
            <p>
              Bundled local cases and simulated provider failures. These results
              measure routing and specified checks only. Live Groq accuracy
              requires separate testing.
            </p>
            <select
              aria-label="Check status"
              value={filter}
              onChange={(e) => change(e.target.value)}
            >
              <option value="all">All checks</option>
              <option value="failed">Failures</option>
            </select>
            <div className="checks">
              <Table
                heads={["Question", "Ran", "Status"]}
                rows={b.cases
                  .filter((x) => filter === "all" || !x.passed)
                  .map((x) => [
                    x.question,
                    x.observed.join(", "),
                    x.passed ? "Pass" : "Review",
                  ])}
              />
            </div>
          </>
        ) : (
          <p>Run benchmark.py to populate this view.</p>
        )}
      </article>
    </>
  );
}

function App() {
  const [d, set] = use(),
    [p, go] = use(0),
    [metric, measure] = use("rate"),
    [arm, pick] = use(0),
    [question, write] = use(questions[0]),
    [runs, log] = use([]),
    [active, select] = use(),
    [online, enable] = use(false),
    [busy, wait] = use(false),
    [error, warn] = use(""),
    [budget, B] = use(1000),
    [cost, C] = use(0.05),
    [margin, M] = use(40),
    [sim, show] = use([]);
  const [follow, link] = use(false),
    [explain, setExplain] = use(false);
  const inputs = { budget: +budget, cost: +cost, margin: +margin / 100 };
  useEffect(() => {
    api("data")
      .then(set)
      .catch((e) => warn(e.message));
    api("runs")
      .then(log)
      .catch((e) => warn(e.message));
  }, []);
  useEffect(() => {
    let live = true;
    warn("");
    show([]);
    let id = setTimeout(
      () =>
        api("simulate", inputs)
          .then((x) => live && show(x))
          .catch((e) => live && warn(e.message)),
      180,
    );
    return () => {
      live = false;
      clearTimeout(id);
    };
  }, [budget, cost, margin]);
  if (!d) return <main>{error || "Preparing the Hillstrom experiment…"}</main>;
  const r = runs.find((x) => x.id === active) || runs[0],
    policy = d.policies[arm],
    top = Math.max(...d.arms.map((x) => x[metric]));
  async function ask() {
    wait(true);
    warn("");
    try {
      let x = await api("ask", {
        ...inputs,
        question,
        online,
        explain: online && explain,
        parent: follow && r ? r.id : null,
      });
      log([x, ...runs].slice(0, 50));
      select(x.id);
      if (Object.keys(x.overrides || {}).length) {
        B(x.inputs.budget);
        C(x.inputs.cost);
        M(+(x.inputs.margin * 100).toFixed(5));
      }
      link(false);
    } catch (e) {
      warn(e.message);
    } finally {
      wait(false);
    }
  }
  async function review(s) {
    try {
      await api("review/" + r.id + "/" + s, {});
      log(runs.map((x) => (x === r ? { ...x, status: s } : x)));
    } catch (e) {
      warn(e.message);
    }
  }
  const stats = (
    <section className="cards">
      {[
        ["Customers", fmt(d.n), "3 randomized groups"],
        [
          "Purchases",
          fmt(d.arms.reduce((n, x) => n + x.buyers, 0)),
          "14-day observation window",
        ],
        ["A vs control", "+" + pp(d.tests[0].delta), "Conversion lift"],
        ["B vs control", "+" + pp(d.tests[1].delta), "Conversion lift"],
      ].map(([k, v, l]) => (
        <article key={k}>
          <small>{k}</small>
          <strong>{v}</strong>
          <span>{l}</span>
        </article>
      ))}
    </section>
  );
  const detail = r && (
    <article>
      <div className="row">
        <small>
          {r.mode} · {r.elapsed} ms · {r.tokens} tokens
        </small>
        <div className="chips">
          <a href={"/api/report/" + r.id}>
            <Download size={15} />
            Report
          </a>
          <Export data={r} />
        </div>
      </div>
      <h2>{r.question}</h2>
      {r.warning && <p role="alert">{r.warning}</p>}
      <div className="chips">
        {r.verified && <span className="badge">Tool outputs checked</span>}
        {Object.keys(r.evidence).map((t) => (
          <span className="tag" key={t}>
            {t}
          </span>
        ))}
      </div>
      {r.attempts?.map((a) => (
        <p key={a}>{a}</p>
      ))}
      <div className="meta">
        {r.model && (
          <span>
            {r.model} · {r.calls} provider requests
          </span>
        )}
        {r.context?.question && <p>Follow-up to “{r.context.question}”</p>}
      </div>
      {r.sections ? (
        r.sections.map((x) => (
          <section className="finding" key={x.title}>
            <h3>{x.title}</h3>
            <p>{x.body}</p>
          </section>
        ))
      ) : (
        <p className="answer">{r.answer}</p>
      )}
      <details open={p === 5}>
        <summary>Execution trace</summary>
        {r.trace.map((t, i) => (
          <div className="step" key={i}>
            <b>{t.tool}</b> {t.detail} <span>{t.ms} ms</span>
          </div>
        ))}
      </details>
      <div className="row">
        <small>Review · {r.status}</small>
        {r.status === "Pending" && (
          <div>
            <button onClick={() => review("Rejected")}>Reject</button>{" "}
            <button
              className="primary"
              disabled={r.verified === false}
              onClick={() => review("Approved")}
            >
              Approve report
            </button>
          </div>
        )}
      </div>
      <span>Review is recorded locally. No emails are sent.</span>
    </article>
  );
  return (
    <>
      <aside>
        <div className="brand">
          <ChartNoAxesCombined /> CausalIQ
        </div>
        <nav>
          {pages.map((name, i) => {
            let Icon = icons[i];
            return (
              <button
                className={p === i ? "on" : ""}
                key={name}
                onClick={() => {
                  go(i);
                  warn("");
                }}
              >
                <Icon size={18} />
                {name}
              </button>
            );
          })}
        </nav>
        <footer>
          <Database size={17} /> Hillstrom · 2008
          <br />
          64,000 observations
        </footer>
      </aside>
      <main>
        <header>
          <small>CausalIQ 3.0.1 / {pages[p]}</small>
          <span className="badge">
            ● {online ? "Groq selected" : "Local rules"}
          </span>
        </header>
        <div className="row">
          <h1>{p === 0 ? "Campaign overview" : pages[p]}</h1>
          {p === 0 && <Export data={d} />}
        </div>
        {error && <p role="alert">{error}</p>}
        {p === 0 && (
          <>
            {stats}
            <section className="split">
              <article>
                <div className="row">
                  <h2>Performance by group</h2>
                  <select
                    aria-label="Metric"
                    value={metric}
                    onChange={(e) => measure(e.target.value)}
                  >
                    <option value="rate">Conversion</option>
                    <option value="visits">Visits</option>
                    <option value="revenue">Spend</option>
                  </select>
                </div>
                {d.arms
                  .slice(1)
                  .concat(d.arms[0])
                  .map((x) => (
                    <div className="bar" key={x.arm}>
                      <div className="row">
                        {labels[x.arm]}
                        <b>
                          {metric === "revenue"
                            ? cash(x[metric])
                            : pct(x[metric])}
                        </b>
                      </div>
                      <div className="track">
                        <div
                          style={{
                            background: colors[x.arm],
                            width: (100 * x[metric]) / top + "%",
                          }}
                        />
                      </div>
                    </div>
                  ))}
                <span>
                  A · Men's merchandise &nbsp; B · Women's merchandise
                </span>
              </article>
              <article className="dark">
                <small>Experiment finding</small>
                <h2>Campaign A leads on conversion</h2>
                <p>
                  A generated about {(1000 * d.tests[0].delta).toFixed(1)}{" "}
                  additional purchases per 1,000 customers versus no email.
                  Profit depends on campaign costs.
                </p>
                <button onClick={() => go(2)}>
                  Review evidence <ArrowUpRight size={16} />
                </button>
              </article>
            </section>
            <article>
              <div className="row">
                <h2>Experiment groups</h2>
                <button onClick={() => go(6)}>Compare models →</button>
              </div>
              <Table
                heads={[
                  "Group",
                  "Customers",
                  "Visits",
                  "Buyers",
                  "Conversion",
                  "Spend / person",
                ]}
                rows={d.arms.map((x) => [
                  labels[x.arm],
                  fmt(x.n),
                  pct(x.visits),
                  x.buyers,
                  pct(x.rate),
                  cash(x.revenue),
                ])}
              />
            </article>
            <button className="primary" onClick={() => go(1)}>
              <Sparkles size={16} /> Ask about this experiment{" "}
              <ArrowRight size={16} />
            </button>
          </>
        )}
        {p === 1 && (
          <>
            <article>
              <h2>Ask about the email experiment</h2>
              <textarea
                aria-label="Question"
                maxLength={500}
                value={question}
                onChange={(e) => write(e.target.value)}
              />
              <div className="chips">
                {questions.map((q) => (
                  <button key={q} onClick={() => write(q)}>
                    {q}
                  </button>
                ))}
              </div>
              <p>
                Defaults from{" "}
                <button onClick={() => go(4)}>simulator settings</button> ·{" "}
                {cash(+budget)} budget · {cash(+cost)} per email · {margin}%
                margin. Update these settings in your question with “$700
                budget, $0.05 per email, 40% margin”.
              </p>
              {online && (
                <label className="switch">
                  <input
                    type="checkbox"
                    checked={explain}
                    onChange={(e) => setExplain(e.target.checked)}
                  />{" "}
                  Add optional Groq commentary · one extra request · review
                  interpretation before use
                </label>
              )}
              {r && (
                <label className="switch">
                  <input
                    type="checkbox"
                    checked={follow}
                    onChange={(e) => link(e.target.checked)}
                  />{" "}
                  Compare with selected run · {r.question.slice(0, 80)}
                </label>
              )}
              <div className="row">
                {d.provider ? (
                  <label>
                    <input
                      type="checkbox"
                      checked={online}
                      onChange={(e) => enable(e.target.checked)}
                    />{" "}
                    Use Groq · {d.model} · Send question, linked context and
                    aggregate results
                  </label>
                ) : (
                  <span>
                    Local mode · To use Groq, restart with Start_CausalIQ.bat
                  </span>
                )}
                <button
                  className="primary"
                  disabled={busy || question.trim().length < 2}
                  onClick={ask}
                >
                  {busy ? "Running…" : "Run analysis"} <ArrowRight size={16} />
                </button>
              </div>
            </article>
            {detail}
          </>
        )}
        {p === 6 && <Models />}
        {p === 7 && <Evaluation runs={runs} />}
        {p === 2 && (
          <>
            {stats}
            <Design />
            <article>
              <h2>Purchase conversion differences</h2>
              <p>
                Positive values favor the first group. Intervals show
                uncertainty in percentage points (pp).
              </p>
              <Table
                heads={[
                  "Contrast",
                  "Difference",
                  "Lower",
                  "Upper",
                  "Adjusted p",
                ]}
                rows={d.tests.map((x) => [
                  x.pair,
                  pp(x.delta),
                  pp(x.lo),
                  pp(x.hi),
                  x.p.toExponential(2),
                ])}
              />
              <p>
                Two-sided proportion tests · Bonferroni correction across three
                comparisons · 95% simultaneous Wald intervals.
              </p>
            </article>
            <article>
              <h2>Conversion lift and uncertainty</h2>
              <p>
                Each line spans the simultaneous interval. The dot marks the
                estimated increase.
              </p>
              {d.tests.map((t) => (
                <div className="interval" key={t.pair}>
                  <b>{t.pair}</b>
                  <div className="ruler">
                    <i
                      style={{
                        left: 10000 * t.lo + "%",
                        width: 10000 * (t.hi - t.lo) + "%",
                      }}
                    />
                    <em style={{ left: 10000 * t.delta + "%" }} />
                  </div>
                  <span>{pp(t.delta)}</span>
                </div>
              ))}
              <span>Scale from 0 to 1 percentage point</span>
            </article>
            <article>
              <h2>Assignment checks</h2>
              <p>
                Required fields complete. Group size balance p ={" "}
                {d.balance.toFixed(3)}. This check cannot prove randomization.
                Customer IDs are unavailable for duplicate checks.
              </p>
              <button onClick={() => go(4)}>Test profitability →</button>
            </article>
          </>
        )}
        {p === 3 && (
          <>
            <article>
              <div className="row">
                <h2>Incremental purchases per 1,000 eligible customers</h2>
                <select
                  aria-label="Campaign"
                  value={arm}
                  onChange={(e) => pick(+e.target.value)}
                >
                  <option value="0">Campaign A</option>
                  <option value="1">Campaign B</option>
                </select>
              </div>
              <p>
                Held out {fmt(policy.n)} customers with {policy.buyers}{" "}
                purchases. Each row compares strategies at the same contact
                limit.
              </p>
              <Table
                heads={[
                  "Reach",
                  "Uplift ranking",
                  "Approx. 95% interval",
                  "Purchase ranking",
                  "Random",
                ]}
                rows={policy.rows.map((x) => [
                  x.pct + "%",
                  x.Uplift.toFixed(2),
                  (x.Uplift - x.error).toFixed(2) +
                    " to " +
                    (x.Uplift + x.error).toFixed(2),
                  x.Purchase.toFixed(2),
                  x.Random.toFixed(2),
                ])}
              />
              <h3>Targeting performance</h3>
              <svg
                viewBox="0 0 640 214"
                role="img"
                aria-label="Incremental purchases per thousand by reach"
                style={{ width: "100%", maxHeight: 300 }}
              >
                {[0, 1, 2, 3, 4, 5, 6, 7].map((y) => (
                  <g key={y}>
                    <text x="4" y={177 - 22 * y} fill="#586d80" fontSize="12">
                      {y}
                    </text>
                    <line
                      x1="30"
                      x2="608"
                      y1={173 - 22 * y}
                      y2={173 - 22 * y}
                      stroke="#e6edf2"
                    />
                  </g>
                ))}
                {policy.rows.map((x) => (
                  <text
                    key={x.pct}
                    x={30 + x.pct * 5.7}
                    textAnchor="middle"
                    y="197"
                    fill="#586d80"
                    fontSize="12"
                  >
                    {x.pct}%
                  </text>
                ))}
                {["Random", "Purchase", "Uplift"].map((k, i) => (
                  <polyline
                    key={k}
                    fill="none"
                    stroke={["#778799", "#7562cb", "#0a8275"][i]}
                    strokeWidth="2.8"
                    strokeDasharray={i === 0 ? "5 4" : undefined}
                    points={
                      "30,173 " +
                      policy.rows
                        .map((x) => 30 + x.pct * 5.7 + "," + (173 - x[k] * 22))
                        .join(" ")
                    }
                  />
                ))}
              </svg>
              <div className="chips">
                <b style={{ color: "#0a8275" }}>Uplift</b>
                <b style={{ color: "#7562cb" }}>Purchase</b>
                <b style={{ color: "#647687" }}>Random</b>
              </div>
              <p>
                Two logistic models estimate purchase probabilities with and
                without email. Their difference determines uplift rank. Sparse
                purchases make the estimates noisy. Validate a chosen strategy
                on fresh data.
              </p>
            </article>
            <article>
              <h2>Conversion by historical purchase channel</h2>
              <Table
                heads={["Channel", "Control", "A", "B"]}
                rows={["Web", "Phone", "Multichannel"].map((c) => [
                  c,
                  ...d.arms.map((x) =>
                    pct(
                      d.channels.find((y) => y.arm === x.arm && y.channel === c)
                        .rate,
                    ),
                  ),
                ])}
              />
              <p>
                Exploratory groups only. Channel differences may reflect
                customer mix.
              </p>
            </article>
          </>
        )}
        {p === 4 && (
          <>
            <article>
              <h2>Campaign assumptions</h2>
              <p>
                Simulate random outreach to a similar audience of up to 64,000
                people. These costs and margins are editable assumptions.
              </p>
              <div className="inputs">
                {[
                  ["Budget ($)", budget, B, 0, 1e7],
                  ["Cost per email ($)", cost, C, 0.01, 100],
                  ["Gross margin (%)", margin, M, 0, 100],
                ].map(([l, v, f, min, max]) => (
                  <label key={l}>
                    {l}
                    <input
                      type="number"
                      min={min}
                      max={max}
                      value={v}
                      step=".01"
                      onChange={(e) => f(e.target.value)}
                    />
                  </label>
                ))}
              </div>
              <button onClick={() => B(+(budget * 0.7).toFixed(2))}>
                Reduce budget by 30%
              </button>
            </article>
            <section className="split">
              {sim.map((x) => (
                <article key={x.arm}>
                  <small>Campaign {x.arm} · Estimated net</small>
                  <strong>{cash(x.net)}</strong>
                  <p>
                    Range {cash(x.low)} to {cash(x.high)}
                  </p>
                  <p>
                    {fmt(x.contacts)} contacts · {cash(x.outlay)} cost
                  </p>
                  <span>Break-even contact cost {cash(x.breakeven)}</span>
                </article>
              ))}
            </section>
            <p>
              Net = contacts × (incremental spend per person × margin − email
              cost). Ranges reflect sampling uncertainty in mean spend only. No
              guarantee of future returns.
            </p>
            <button
              className="primary"
              onClick={() => {
                write("Is the campaign profitable?");
                go(1);
              }}
            >
              Review with analyst →
            </button>
          </>
        )}
        {p === 5 && (
          <>
            {!r ? (
              <article>
                No analyses yet.{" "}
                <button onClick={() => go(1)}>Open analyst</button>
              </article>
            ) : (
              <>
                <select
                  aria-label="Past analyses"
                  value={r.id}
                  onChange={(e) => select(e.target.value)}
                >
                  {runs.map((x) => (
                    <option value={x.id} key={x.id}>
                      {new Date(x.created).toLocaleString()} ·{" "}
                      {x.question.slice(0, 65)}
                    </option>
                  ))}
                </select>
                {detail}
              </>
            )}
          </>
        )}
      </main>
    </>
  );
}
createRoot(document.getElementById("root")).render(<App />);
