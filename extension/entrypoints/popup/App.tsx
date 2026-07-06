import { useMemo, useState } from "react";
import { ApiError, decodeBrief } from "./api";
import type { BriefResult, RunResponse, Severity } from "./types";
import "./App.css";

const SAMPLE = `We need a landing page for a B2B SaaS analytics product.
The page should explain the product, include pricing teaser,
capture emails, and be ready in 2 weeks.
Budget is limited. We also need copy suggestions and basic SEO.`;

type UiState =
  | { kind: "idle" }
  | { kind: "loading" }
  | { kind: "success"; run: RunResponse }
  | { kind: "error"; message: string };

export default function App() {
  const [text, setText] = useState("");
  const [state, setState] = useState<UiState>({ kind: "idle" });
  const [copied, setCopied] = useState(false);

  const canRun = text.trim().length > 0 && state.kind !== "loading";

  async function run() {
    setState({ kind: "loading" });
    setCopied(false);
    try {
      const resp = await decodeBrief(text);
      if (resp.status === "failed") {
        // Бэкенд отдал прогон со статусом failed — показываем безопасную ошибку.
        setState({
          kind: "error",
          message: resp.error?.message ?? "Не удалось разобрать бриф.",
        });
      } else {
        setState({ kind: "success", run: resp });
      }
    } catch (e) {
      const message =
        e instanceof ApiError ? e.message : "Неожиданная ошибка при запросе.";
      setState({ kind: "error", message });
    }
  }

  async function copyResult() {
    if (state.kind !== "success" || !state.run.result) return;
    await navigator.clipboard.writeText(
      JSON.stringify(state.run.result, null, 2),
    );
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  }

  return (
    <div className="app">
      <header>
        <h1>AI Brief Decoder</h1>
        <p className="subtitle">Бриф → структурированный разбор</p>
      </header>

      <textarea
        value={text}
        onChange={(e) => setText(e.target.value)}
        placeholder="Вставьте текст клиентского брифа или задачи…"
        rows={7}
      />

      <div className="actions">
        <button className="primary" onClick={run} disabled={!canRun}>
          {state.kind === "loading" ? "Разбираю…" : "Разобрать"}
        </button>
        <button
          className="ghost"
          onClick={() => setText(SAMPLE)}
          disabled={state.kind === "loading"}
        >
          Пример
        </button>
      </div>

      {state.kind === "loading" && (
        <div className="status loading" role="status">
          <span className="spinner" /> Обращаюсь к LLM…
        </div>
      )}

      {state.kind === "error" && (
        <div className="status error" role="alert">
          <strong>Ошибка:</strong> {state.message}
        </div>
      )}

      {state.kind === "success" && state.run.result && (
        <ResultView
          result={state.run.result}
          runId={state.run.id}
          onCopy={copyResult}
          copied={copied}
        />
      )}
    </div>
  );
}

function ResultView({
  result,
  runId,
  onCopy,
  copied,
}: {
  result: BriefResult;
  runId: string;
  onCopy: () => void;
  copied: boolean;
}) {
  return (
    <div className="result">
      <div className="result-head">
        <span className="run-id" title={runId}>
          run {runId.slice(0, 8)}
        </span>
        <button className="copy" onClick={onCopy}>
          {copied ? "Скопировано ✓" : "Копировать JSON"}
        </button>
      </div>

      <Section title="Резюме">
        <p>{result.summary}</p>
      </Section>

      <ListSection title="Цели" items={result.goals} />
      <ListSection title="Артефакты" items={result.deliverables} />
      <ListSection title="Ограничения" items={result.constraints} />

      {result.risks.length > 0 && (
        <Section title="Риски">
          <ul className="risks">
            {result.risks.map((r, i) => (
              <li key={i}>
                <SeverityBadge severity={r.severity} />
                <div>
                  <div className="risk-title">{r.risk}</div>
                  <div className="risk-reason">{r.reason}</div>
                </div>
              </li>
            ))}
          </ul>
        </Section>
      )}

      <ListSection
        title="Уточняющие вопросы"
        items={result.clarifying_questions}
      />

      <Section title="Рекомендуемое действие">
        <p>{result.recommended_next_action}</p>
      </Section>
    </div>
  );
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section>
      <h2>{title}</h2>
      {children}
    </section>
  );
}

function ListSection({ title, items }: { title: string; items: string[] }) {
  if (!items || items.length === 0) return null;
  return (
    <Section title={title}>
      <ul>
        {items.map((it, i) => (
          <li key={i}>{it}</li>
        ))}
      </ul>
    </Section>
  );
}

function SeverityBadge({ severity }: { severity: Severity }) {
  const label = useMemo(
    () => ({ low: "низкий", medium: "средний", high: "высокий" })[severity],
    [severity],
  );
  return <span className={`badge badge-${severity}`}>{label}</span>;
}
