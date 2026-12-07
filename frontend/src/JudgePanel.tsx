import { useCallback, useEffect, useRef, useState } from "react";
import { Panel } from "./components";

type Job = {
  id: string;
  exercise: string;
  language: string;
  samples_only: boolean;
  state: string;
  outcome: string | null;
  created_at: string;
  result: {
    passed: number;
    total: number;
    failed_sample: number | null;
  } | null;
};
type History = { available: boolean; submissions: Job[] };
const labels: Record<string, string> = {
  queued: "Queued",
  running: "Running",
  completed: "Complete",
  failed: "Infrastructure error",
  cancelled: "Cancelled",
  accepted: "Accepted",
  samples_passed: "Samples passed",
  wrong_answer: "Wrong answer",
  compilation_error: "Compilation error",
  runtime_error: "Runtime error",
  time_limit: "Time limit",
  memory_limit: "Memory limit",
  output_limit: "Output limit",
  infrastructure_error: "Infrastructure error",
};

async function judgeRequest<T>(
  path: string,
  body?: object,
  csrf?: string,
): Promise<T> {
  const response = await fetch("/api/v1/judge" + path, {
    method: body ? "POST" : "GET",
    credentials: "same-origin",
    signal: AbortSignal.timeout(8000),
    ...(body
      ? {
          headers: {
            "Content-Type": "application/json",
            "X-CSRF-Token": csrf ?? "",
          },
          body: JSON.stringify(body),
        }
      : {}),
  });
  const data = await response.json();
  if (!response.ok)
    throw new Error(data.error?.message ?? "Judge request failed.");
  return data;
}

export default function JudgePanel({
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
  const [history, setHistory] = useState<History | null>(null);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  const retry = useRef<{ signature: string; key: string } | null>(null);
  const load = useCallback(
    async () => setHistory(await judgeRequest<History>("")),
    [],
  );

  useEffect(() => {
    let active = true;
    let timer: number;
    async function poll() {
      try {
        const result = await judgeRequest<History>("");
        if (active) setHistory(result);
      } catch {
        if (active) setHistory(null);
      } finally {
        if (active) timer = window.setTimeout(poll, 2000);
      }
    }
    void poll();
    return () => {
      active = false;
      window.clearTimeout(timer);
    };
  }, []);

  async function action(path: string, body: object, message: string) {
    setPending(true);
    setError("");
    setNotice("");
    try {
      await judgeRequest(path, body, csrf);
      retry.current = null;
      setNotice(message);
      await load();
    } catch (problem) {
      setError(
        problem instanceof Error ? problem.message : "Judge request failed.",
      );
    } finally {
      setPending(false);
    }
  }

  function submit(samples: boolean) {
    const signature = JSON.stringify([exercise, language, code, samples]);
    const key =
      retry.current?.signature === signature
        ? retry.current.key
        : crypto.randomUUID();
    retry.current = { signature, key };
    void action(
      "",
      { exercise, language, source: code, samples_only: samples, key },
      samples ? "Sample run queued." : "Submission queued.",
    );
  }

  const records =
    history?.submissions.filter((item) => item.exercise === exercise) ?? [];
  const disabled = !history?.available || pending || tooLong || !code.trim();
  return (
    <Panel title="Judge and submission history">
      <p>
        {history?.available
          ? "The isolated judge is ready."
          : "The isolated judge is offline."}
      </p>
      <div className="workspace-actions">
        <button type="button" disabled={disabled} onClick={() => submit(true)}>
          Run sample cases
        </button>
        <button type="button" disabled={disabled} onClick={() => submit(false)}>
          Submit for judging
        </button>
      </div>
      {notice && <p role="status">{notice}</p>}
      {error && <p role="alert">{error}</p>}
      <ul
        className="submission-history"
        aria-label="Submissions for this exercise"
      >
        {records.map((item) => (
          <li key={item.id}>
            <p>
              <strong>
                {labels[item.outcome ?? item.state] ?? item.state}
              </strong>
              {" · "}
              {item.samples_only ? "Samples" : "Full submission"}
              {" · "}
              {item.language}
            </p>
            {item.result && (
              <p>
                {item.result.passed} of {item.result.total} cases passed
                {item.result.failed_sample !== null
                  ? ` · Sample ${item.result.failed_sample} failed`
                  : ""}
              </p>
            )}
            {(item.state === "queued" || item.state === "running") && (
              <button
                type="button"
                disabled={pending}
                onClick={() =>
                  void action(
                    "/" + item.id + "/cancel",
                    {},
                    "Submission cancelled.",
                  )
                }
              >
                Cancel {item.samples_only ? "sample run" : "submission"}
              </button>
            )}
          </li>
        ))}
      </ul>
      {!records.length && <p>No runs for this exercise yet.</p>}
    </Panel>
  );
}
