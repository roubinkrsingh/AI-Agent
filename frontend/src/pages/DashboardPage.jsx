import { useState } from "react";

import { generateChart } from "../api/chartApi";
import { DynamicChartRenderer } from "../components/DynamicChartRenderer";
import { samplePayload } from "../data/samplePayload";

const chartOptions = [
  { value: "bar", label: "Bar" },
  { value: "line", label: "Line" },
  { value: "pie", label: "Pie" },
  { value: "area", label: "Area" }
];

export function DashboardPage() {
  const [title, setTitle] = useState(samplePayload.title);
  const [chartType, setChartType] = useState(samplePayload.chartType);
  const [jsonInput, setJsonInput] = useState(JSON.stringify(samplePayload.athenaResult, null, 2));
  const [response, setResponse] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleGenerate(event) {
    event.preventDefault();
    setLoading(true);
    setError("");

    try {
      const athenaResult = JSON.parse(jsonInput);
      const nextResponse = await generateChart({
        title: title || undefined,
        chartType,
        athenaResult
      });
      setResponse(nextResponse);
    } catch (requestError) {
      if (requestError instanceof SyntaxError) {
        setError("The Athena JSON is not valid. Fix the JSON and try again.");
      } else {
        const serverMessage =
          requestError?.response?.data?.detail?.message || "Chart generation failed.";
        const issues = requestError?.response?.data?.detail?.issues || [];
        const issueMessage = issues.length ? ` ${issues.join(" ")}` : "";
        setError(`${serverMessage}${issueMessage}`);
      }
      setResponse(null);
    } finally {
      setLoading(false);
    }
  }

  function loadSample() {
    setTitle(samplePayload.title);
    setChartType(samplePayload.chartType);
    setJsonInput(JSON.stringify(samplePayload.athenaResult, null, 2));
    setError("");
  }

  return (
    <main className="min-h-screen bg-grid-fade px-4 py-8 text-slate-100 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-7xl">
        <section className="mb-8 grid gap-6 lg:grid-cols-[1.05fr_0.95fr]">
          <div className="glass-panel p-8">
            <p className="mb-4 text-sm font-semibold uppercase tracking-[0.28em] text-cyan-200/70">
              AI Chart Rendering System
            </p>
            <h1 className="max-w-2xl text-4xl font-semibold tracking-tight text-white sm:text-5xl">
              Generate secure Recharts JSX from Athena results and render it live.
            </h1>
            <p className="mt-5 max-w-2xl text-base leading-7 text-slate-300">
              The backend normalizes Athena JSON, asks the model for JSX only, validates the syntax,
              rejects unsafe patterns, retries repairs, and returns a render-ready chart payload for
              the frontend.
            </p>
          </div>

          <div className="glass-panel flex flex-col justify-between p-8">
            <div>
              <p className="text-sm font-semibold uppercase tracking-[0.2em] text-orange-200/75">
                Response Contract
              </p>
              <pre className="mt-4 overflow-x-auto rounded-3xl bg-slate-950/70 p-5 text-xs leading-6 text-cyan-100/85">
{`{
  "title": "Sales by Country",
  "chartType": "bar",
  "jsx": "<ResponsiveContainer>...</ResponsiveContainer>",
  "data": [...]
}`}
              </pre>
            </div>
            <div className="mt-6 grid gap-3 text-sm text-slate-300 sm:grid-cols-2">
              <div className="rounded-2xl border border-white/10 bg-slate-950/50 p-4">
                JSX is rendered through <span className="text-cyan-200">react-jsx-parser</span> with
                a strict Recharts allowlist.
              </div>
              <div className="rounded-2xl border border-white/10 bg-slate-950/50 p-4">
                Unsafe patterns like <span className="text-orange-300">fetch</span>,
                <span className="ml-1 text-orange-300">axios</span>, and event handlers are blocked.
              </div>
            </div>
          </div>
        </section>

        <section className="grid gap-6 xl:grid-cols-[420px_minmax(0,1fr)]">
          <form className="glass-panel p-6" onSubmit={handleGenerate}>
            <div className="mb-5">
              <label className="label" htmlFor="title">
                Chart Title
              </label>
              <input
                id="title"
                className="input"
                value={title}
                onChange={(event) => setTitle(event.target.value)}
                placeholder="Optional title override"
              />
            </div>

            <div className="mb-5">
              <label className="label" htmlFor="chartType">
                Chart Type
              </label>
              <select
                id="chartType"
                className="input"
                value={chartType}
                onChange={(event) => setChartType(event.target.value)}
              >
                {chartOptions.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </div>

            <div className="mb-5">
              <label className="label" htmlFor="athenaJson">
                Athena Result JSON
              </label>
              <textarea
                id="athenaJson"
                className="input min-h-[360px] resize-y font-mono text-xs leading-6"
                value={jsonInput}
                onChange={(event) => setJsonInput(event.target.value)}
                spellCheck={false}
              />
            </div>

            <div className="flex flex-wrap gap-3">
              <button
                className="action-button bg-cyan-500 text-slate-950 hover:bg-cyan-300 disabled:cursor-not-allowed disabled:bg-cyan-800 disabled:text-slate-300"
                type="submit"
                disabled={loading}
              >
                {loading ? "Generating..." : "Generate chart"}
              </button>
              <button
                className="action-button border border-white/10 bg-white/5 text-slate-100 hover:bg-white/10"
                type="button"
                onClick={loadSample}
              >
                Load sample
              </button>
            </div>

            {error ? (
              <div className="mt-5 rounded-2xl border border-red-400/30 bg-red-500/10 px-4 py-3 text-sm text-red-100">
                {error}
              </div>
            ) : null}
          </form>

          <div className="grid gap-6">
            <div className="glass-panel p-6">
              <div className="mb-5 flex items-center justify-between gap-4">
                <div>
                  <p className="text-sm font-semibold uppercase tracking-[0.2em] text-cyan-200/75">
                    Live Preview
                  </p>
                  <h2 className="mt-2 text-2xl font-semibold text-white">
                    {response?.title || "Validated chart output"}
                  </h2>
                </div>
                <div className="rounded-full border border-white/10 bg-slate-950/60 px-4 py-2 text-xs uppercase tracking-[0.2em] text-slate-300">
                  {response?.chartType || chartType}
                </div>
              </div>
              <DynamicChartRenderer jsx={response?.jsx} data={response?.data || []} />
            </div>

            <div className="grid gap-6 lg:grid-cols-2">
              <div className="glass-panel p-6">
                <p className="text-sm font-semibold uppercase tracking-[0.2em] text-cyan-200/75">
                  Generated JSX
                </p>
                <pre className="mt-4 overflow-x-auto rounded-3xl bg-slate-950/70 p-5 text-xs leading-6 text-cyan-100/85">
                  <code>{response?.jsx || "Generate a chart to inspect the JSX returned by the API."}</code>
                </pre>
              </div>

              <div className="glass-panel p-6">
                <p className="text-sm font-semibold uppercase tracking-[0.2em] text-cyan-200/75">
                  Normalized Data
                </p>
                <pre className="mt-4 max-h-[420px] overflow-auto rounded-3xl bg-slate-950/70 p-5 text-xs leading-6 text-slate-200/90">
                  <code>{JSON.stringify(response?.data || [], null, 2)}</code>
                </pre>
              </div>
            </div>
          </div>
        </section>
      </div>
    </main>
  );
}
