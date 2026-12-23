import { useEffect, useRef, useState } from "react";
import { Panel } from "./components";

const actions = [
  ["explain", "Explain code"],
  ["debug", "Find a likely issue"],
  ["trace", "Dry run sample"],
  ["compare", "Compare approaches"],
  ["complexity", "Explain complexity"],
  ["inspect", "Inspect source"],
] as const;

export default function MentorPanel({
  exercise,
  language,
  code,
  csrf,
  tooLong,
}: {
  exercise: string;
  language: string;
  code: string;
  csrf: string;
  tooLong: boolean;
}) {
  const [answer, setAnswer] = useState("");
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  const active = useRef<AbortController | null>(null);

  useEffect(() => () => active.current?.abort(), []);

  function cancel() {
    active.current?.abort();
    active.current = null;
    setPending(false);
  }

  async function ask(mode: string, hintLevel?: number) {
    cancel();
    const controller = new AbortController();
    active.current = controller;
    setPending(true);
    setError("");
    setAnswer("");
    try {
      const response = await fetch("/api/v1/mentor", {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf },
        body: JSON.stringify({ exercise, language, mode, source: code, hint_level: hintLevel }),
        signal: AbortSignal.any([controller.signal, AbortSignal.timeout(70000)]),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error?.message ?? "Mentor request failed.");
      if (active.current !== controller) return;
      if (result.analysis) {
        setAnswer(Object.entries(result.analysis).map(([key, value]) => `${key}: ${value}`).join("\n"));
      } else if (result.trace) {
        setAnswer(["Expected sample behavior", ...result.trace.steps, `Output: ${result.trace.output}`].join("\n"));
      } else {
        setAnswer(result.answer);
      }
    } catch (problem) {
      if (active.current === controller && !controller.signal.aborted) {
        setError(problem instanceof Error ? problem.message : "Mentor request failed.");
      }
    } finally {
      if (active.current === controller) {
        active.current = null;
        setPending(false);
      }
    }
  }

  return (
    <Panel title="Local AI mentor">
      <p>Ask about the current code and public examples. Model suggestions may be inaccurate.</p>
      <div className="workspace-actions">
        {actions.map(([mode, label]) => (
          <button key={mode} type="button" disabled={pending || tooLong} onClick={() => void ask(mode)}>
            {label}
          </button>
        ))}
        {[1, 2, 3].map((level) => (
          <button key={level} type="button" disabled={pending || tooLong} onClick={() => void ask("hint", level)}>
            Hint {level}
          </button>
        ))}
        {pending && <button type="button" onClick={cancel}>Stop waiting</button>}
      </div>
      {pending && <p role="status">Waiting for the local mentor…</p>}
      {error && <p role="alert">{error}</p>}
      {answer && <p role="status" className="mentor-answer">{answer}</p>}
    </Panel>
  );
}
