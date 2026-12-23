import { lazy, Suspense, useEffect, useRef, useState } from "react";
import { Panel } from "./components";

const MonacoDraft = lazy(() => import("./MonacoDraft"));
type Attempt = { id: string; state: string; outcome: string | null };
type Summary = { id: string; title: string; family: string; origin: "ai" | "fallback" };
type Exercise = Summary & {
  statement: string;
  constraints: string;
  selection_reason: string;
  fallback_reason: string | null;
  examples: { values: number[]; expected: number }[];
  starter: string;
  attempts: Attempt[];
};
type Overview = {
  csrf_token: string;
  judge_available: boolean;
  languages: [string, string][];
  exercises: Summary[];
};

async function request<T>(
  path = "",
  method = "GET",
  csrf?: string,
  body?: object,
): Promise<T> {
  const response = await fetch("/api/v1/practice" + path, {
    method,
    credentials: "same-origin",
    signal: AbortSignal.timeout(method === "POST" && !path ? 90000 : 15000),
    headers: {
      ...(csrf ? { "X-CSRF-Token": csrf } : {}),
      ...(body ? { "Content-Type": "application/json" } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  const payload = await response.json();
  if (!response.ok) throw new Error(payload.error?.message ?? "Practice request failed.");
  return payload as T;
}

export default function AiPractice() {
  const [overview, setOverview] = useState<Overview | null>(null);
  const [selected, setSelected] = useState("");
  const [language, setLanguage] = useState("python");
  const [focus, setFocus] = useState("auto");
  const [exercise, setExercise] = useState<Exercise | null>(null);
  const [code, setCode] = useState("");
  const [plain, setPlain] = useState(false);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [reference, setReference] = useState("");
  const [refresh, setRefresh] = useState(0);
  const drafts = useRef(new Map<string, string>());
  const retry = useRef<{ signature: string; key: string } | null>(null);

  useEffect(() => {
    let active = true;
    request<Overview>()
      .then((data) => {
        if (active) {
          setOverview(data);
          setSelected((current) => current || data.exercises[0]?.id || "");
        }
      })
      .catch((problem) => {
        if (active) setError(problem instanceof Error ? problem.message : "Could not load practice.");
      });
    return () => { active = false; };
  }, [refresh]);

  useEffect(() => {
    if (!selected) return;
    let active = true;
    let timer = 0;
    setExercise(null);
    setReference("");
    retry.current = null;
    async function load() {
      try {
        const data = await request<{ exercise: Exercise }>(
          `/${selected}?language=${encodeURIComponent(language)}`,
        );
        if (!active) return;
        setExercise(data.exercise);
        setCode(drafts.current.get(`${selected}:${language}`) ?? data.exercise.starter);
        if (data.exercise.attempts.some((a) => ["queued", "running"].includes(a.state)))
          timer = window.setTimeout(load, 2000);
      } catch (problem) {
        if (active) setError(problem instanceof Error ? problem.message : "Could not load exercise.");
      }
    }
    void load();
    return () => { active = false; window.clearTimeout(timer); };
  }, [selected, language, refresh]);

  function edit(value: string) {
    setCode(value);
    drafts.current.set(`${selected}:${language}`, value);
  }

  async function generate() {
    if (!overview) return;
    setPending(true); setError(""); setNotice("");
    try {
      const data = await request<{ exercise: Exercise }>("", "POST", overview.csrf_token, { focus });
      setOverview({ ...overview, exercises: [data.exercise, ...overview.exercises] });
      setSelected(data.exercise.id);
      setLanguage("python");
      setNotice(data.exercise.origin === "ai" ? "AI draft validated." : "Verified fallback selected.");
    } catch (problem) {
      setError(problem instanceof Error ? problem.message : "Could not create practice.");
    } finally { setPending(false); }
  }

  async function submit() {
    if (!overview || !exercise) return;
    setPending(true); setError(""); setNotice("");
    const signature = JSON.stringify([selected, language, code]);
    if (retry.current?.signature !== signature)
      retry.current = { signature, key: crypto.randomUUID() };
    try {
      await request(`/${selected}/submit`, "POST", overview.csrf_token, {
        language, source: code, key: retry.current!.key,
      });
      retry.current = null;
      setNotice("Submission queued for the local judge.");
      setRefresh((n) => n + 1);
    } catch (problem) {
      setError(problem instanceof Error ? problem.message : "Could not submit.");
    } finally { setPending(false); }
  }

  async function showReference() {
    setError("");
    try {
      const data = await request<{ reference: string }>(`/${selected}/reference`);
      setReference(data.reference);
    } catch (problem) {
      setError(problem instanceof Error ? problem.message : "Could not load reference.");
    }
  }

  return (
    <>
      <div className="intro">
        <p className="overline">Student workspace</p>
        <h1>AI practice mode</h1>
        <p>Create an original practice scenario and submit it to the local judge.</p>
      </div>
      {error && <p role="alert">{error} <button onClick={() => setRefresh((n) => n + 1)}>Retry</button></p>}
      {notice && <p role="status">{notice}</p>}
      {!overview && !error && <p role="status">Loading practice…</p>}
      {!overview && error && <a href="#account">Open your account</a>}
      {overview && (
        <div className="lesson-flow grid gap-5">
          <Panel title="Create practice">
            <label>Practice focus{" "}
              <select value={focus} disabled={pending} onChange={(e) => setFocus(e.target.value)}>
                <option value="auto">Suggested focus</option>
                <option value="control">Adjacent comparisons</option>
                <option value="sequences">Repeated values</option>
              </select>
            </label>{" "}
            <button disabled={pending} onClick={() => void generate()}>
              {pending ? "Working…" : "Generate practice"}
            </button>
            <p>Suggestions use learning insights only when personalized analysis is enabled.</p>
          </Panel>
          {overview.exercises.length > 0 && (
            <Panel title="Your practice">
              <label>Exercise{" "}
                <select value={selected} disabled={pending} onChange={(e) => {
                  setSelected(e.target.value); setNotice(""); setError("");
                }}>
                  {overview.exercises.map((item) => <option key={item.id} value={item.id}>{item.title}</option>)}
                </select>
              </label>
            </Panel>
          )}
          {exercise && (
            <>
              <Panel title={exercise.title}>
                <p>{exercise.origin === "ai" ? "AI-generated and validated" : "Verified original fallback"}</p>
                {exercise.fallback_reason && <p>Fallback reason · {exercise.fallback_reason.replaceAll("_", " ")}</p>}
                <p>{exercise.selection_reason}</p>
                <p>{exercise.statement}</p>
                <p>{exercise.constraints}</p>
                <h3>Public examples</h3>
                <ul>{exercise.examples.map((example) => (
                  <li key={JSON.stringify(example.values)}>
                    <code>{JSON.stringify(example.values)}</code> → <samp>{example.expected}</samp>
                  </li>
                ))}</ul>
              </Panel>
              <Panel title="Practice editor">
                <label>Language{" "}
                  <select value={language} disabled={pending} onChange={(e) => setLanguage(e.target.value)}>
                    {overview.languages.map(([id, name]) => <option key={id} value={id}>{name}</option>)}
                  </select>
                </label>{" "}
                <button onClick={() => setPlain(!plain)}>{plain ? "Use code editor" : "Use plain text editor"}</button>
                {plain ? (
                  <label className="workspace-plain">Code editor
                    <textarea value={code} onChange={(e) => edit(e.target.value)} spellCheck={false} />
                  </label>
                ) : (
                  <Suspense fallback={<p role="status">Loading editor…</p>}>
                    <MonacoDraft code={code} language={language} onChange={edit}
                      onSave={() => setNotice("Draft kept in this tab.")} />
                  </Suspense>
                )}
                {!overview.judge_available && <p>The isolated judge is offline. Start it to submit.</p>}
                {!overview.judge_available && <button onClick={() => setRefresh((n) => n + 1)}>Check judge again</button>}
                <button disabled={pending || !overview.judge_available || !code}
                  onClick={() => void submit()}>Submit for judging</button>
              </Panel>
              <Panel title="Attempts">
                {exercise.attempts.length ? (
                  <ul>{exercise.attempts.map((attempt) => (
                    <li key={attempt.id}>{(attempt.outcome ?? attempt.state).replaceAll("_", " ")}</li>
                  ))}</ul>
                ) : <p>No submissions yet.</p>}
                {exercise.attempts.some((a) => a.outcome === "accepted") && (
                  <button onClick={() => void showReference()}>Show Python reference</button>
                )}
                {reference && <pre className="lesson-code"><code>{reference}</code></pre>}
              </Panel>
            </>
          )}
        </div>
      )}
      <p><a href="#student">Return to learning desk</a></p>
    </>
  );
}
