import {
  lazy,
  Suspense,
  useCallback,
  useEffect,
  useRef,
  useState,
} from "react";
import { Panel } from "./components";
import { journalKey, readJournal, writeJournal } from "./workspaceJournal";
import JudgePanel from "./JudgePanel";
import MentorPanel from "./MentorPanel";

const MonacoDraft = lazy(() => import("./MonacoDraft"));

type Overview = {
  owner: string;
  csrf_token: string;
  preferred_language: string;
  languages: [string, string][];
  exercises: { id: string; title: string }[];
  max_code_bytes: number;
};
type Draft = {
  title: string;
  prompt: string;
  constraints: string;
  starter: string;
  code: string;
  revision: number;
  samples: { input: string; output: string; explanation: string }[];
};

class WorkspaceError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
  }
}

async function request<T>(path = "", init: RequestInit = {}): Promise<T> {
  const response = await fetch("/api/v1/workspace" + path, {
    ...init,
    credentials: "same-origin",
    signal: AbortSignal.timeout(10000),
  });
  const result = await response.json();
  if (!response.ok)
    throw new WorkspaceError(
      result.error?.message ?? "Workspace request failed.",
      response.status,
    );
  return result as T;
}

function EditorSession({
  overview,
  path,
  language,
}: {
  overview: Overview;
  path: string;
  language: string;
}) {
  const storageKey = journalKey(overview.owner, path);
  const [saved, setSaved] = useState<Draft | null>(null);
  const [code, setCode] = useState("");
  const [conflict, setConflict] = useState<Draft | null>(null);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [recovered, setRecovered] = useState(false);
  const [plain, setPlain] = useState(false);
  const [sample, setSample] = useState(0);
  const [refresh, setRefresh] = useState(0);
  const current = useRef("");
  const inFlight = useRef(false);
  const handled = useRef(true);
  const size = new TextEncoder().encode(code).length;
  const tooLong = size > overview.max_code_bytes;
  const dirty = saved !== null && saved.code !== code;

  useEffect(() => {
    let active = true;
    handled.current = true;
    request<Draft>(path)
      .then((result) => {
        if (!active) return;
        const journal = readJournal(storageKey);
        setSaved(result);
        const restored = journal && journal.code !== result.code;
        const text = restored ? journal.code : result.code;
        current.current = text;
        setCode(text);
        setRecovered(Boolean(restored));
        if (!restored) writeJournal(storageKey, null);
        if (restored && journal.revision !== result.revision)
          setConflict(result);
      })
      .catch(() => {
        if (active) setError("Could not load the draft.");
      });
    return () => {
      active = false;
      handled.current = false;
    };
  }, [path, storageKey, refresh]);

  const save = useCallback(async () => {
    if (!saved || !dirty || tooLong || conflict || inFlight.current) return;
    const sent = code;
    inFlight.current = true;
    setSaving(true);
    setError("");
    try {
      const reply = await request<{ revision: number }>(path, {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
          "X-CSRF-Token": overview.csrf_token,
        },
        body: JSON.stringify({ code: sent, revision: saved.revision }),
      });
      if (handled.current) {
        writeJournal(
          storageKey,
          current.current === sent
            ? null
            : { code: current.current, revision: reply.revision },
        );
        setSaved({ ...saved, code: sent, revision: reply.revision });
      }
    } catch (problem) {
      if (!handled.current) return;
      if (problem instanceof WorkspaceError && problem.status === 409) {
        try {
          const latest = await request<Draft>(path);
          if (handled.current) setConflict(latest);
        } catch {
          if (handled.current)
            setError(
              "Could not load the newer draft. Your text is still in this tab.",
            );
        }
      } else {
        setError("Could not save. Your text is still in this tab.");
      }
    } finally {
      inFlight.current = false;
      if (handled.current) setSaving(false);
    }
  }, [
    code,
    conflict,
    dirty,
    overview.csrf_token,
    path,
    saved,
    storageKey,
    tooLong,
  ]);

  useEffect(() => {
    if (!dirty || saving || conflict || error || tooLong) return;
    const timer = window.setTimeout(() => void save(), 700);
    return () => window.clearTimeout(timer);
  }, [conflict, dirty, error, save, saving, tooLong]);

  function edit(text: string) {
    if (!saved) return;
    current.current = text;
    setCode(text);
    setError("");
    writeJournal(
      storageKey,
      text === saved.code && !inFlight.current
        ? null
        : { code: text, revision: saved.revision },
    );
  }

  function resolve(keepMine: boolean) {
    if (!conflict) return;
    const text = keepMine ? current.current : conflict.code;
    current.current = text;
    setSaved(conflict);
    setCode(text);
    writeJournal(
      storageKey,
      text === conflict.code
        ? null
        : { code: text, revision: conflict.revision },
    );
    setConflict(null);
    setRecovered(false);
  }

  if (!saved)
    return (
      <Panel title="Draft">
        {error ? (
          <>
            <p role="alert">{error}</p>
            <button
              onClick={() => {
                setError("");
                setRefresh((value) => value + 1);
              }}
            >
              Retry draft
            </button>
          </>
        ) : (
          <p role="status">Loading draft…</p>
        )}
      </Panel>
    );

  const sampleCase = saved.samples[sample];
  return (
    <div className="workspace-layout grid gap-5">
      <Panel title={saved.title}>
        <p>{saved.prompt}</p>
        <p>{saved.constraints}</p>
        <h3>Sample cases</h3>
        <label>
          Case{" "}
          <select
            value={sample}
            onChange={(event) => setSample(Number(event.target.value))}
          >
            {saved.samples.map((item, index) => (
              <option key={item.input} value={index}>
                Sample {index + 1}
              </option>
            ))}
          </select>
        </label>
        <dl className="sample-values">
          <dt>Input</dt>
          <dd>
            <code>{sampleCase.input}</code>
          </dd>
          <dt>Expected output</dt>
          <dd>
            <samp>{sampleCase.output}</samp>
          </dd>
        </dl>
        <p>{sampleCase.explanation}</p>
        <p>
          Run these samples to compare your output, or submit for the full
          check.
        </p>
      </Panel>
      <Panel title="Your code">
        <div className="workspace-actions">
          <button
            type="button"
            disabled={!dirty || saving || Boolean(conflict) || tooLong}
            onClick={() => void save()}
          >
            Save draft
          </button>
          <button type="button" onClick={() => setPlain((value) => !value)}>
            {plain ? "Use Monaco editor" : "Use plain text editor"}
          </button>
          <details>
            <summary>View starter code</summary>
            <pre>
              <code>{saved.starter}</code>
            </pre>
          </details>
        </div>
        <p role="status">
          {saving
            ? "Saving draft…"
            : dirty
              ? "Unsaved changes"
              : saved.revision
                ? "Draft saved"
                : "Starter code"}
          {" · "}
          {size} of {overview.max_code_bytes} bytes
        </p>
        {recovered && <p>Recovered text from this browser tab.</p>}
        {error && <p role="alert">{error}</p>}
        {tooLong && (
          <p role="alert">The draft is too long to save. Reduce it to 8 KiB.</p>
        )}
        {conflict && (
          <div className="workspace-conflict">
            <p role="alert">
              A newer draft was saved elsewhere. Choose which version to keep.
            </p>
            <details>
              <summary>View newer saved code</summary>
              <pre>
                <code>{conflict.code}</code>
              </pre>
            </details>
            <button type="button" onClick={() => resolve(true)}>
              Keep my draft
            </button>
            <button type="button" onClick={() => resolve(false)}>
              Use saved version
            </button>
          </div>
        )}
        {plain ? (
          <label className="workspace-plain">
            Code editor
            <textarea
              value={code}
              onChange={(event) => edit(event.target.value)}
              spellCheck={false}
              onKeyDown={(event) => {
                if (
                  (event.ctrlKey || event.metaKey) &&
                  event.key.toLowerCase() === "s"
                ) {
                  event.preventDefault();
                  void save();
                }
              }}
            />
          </label>
        ) : (
          <Suspense fallback={<p role="status">Loading editor…</p>}>
            <MonacoDraft
              code={code}
              language={language}
              onChange={edit}
              onSave={() => void save()}
            />
          </Suspense>
        )}
      </Panel>
      <MentorPanel exercise={path.split("/")[1]} language={language} code={code} csrf={overview.csrf_token} tooLong={tooLong} />
      <JudgePanel
        exercise={path.split("/")[1]}
        language={language}
        code={code}
        csrf={overview.csrf_token}
        tooLong={tooLong}
      />
    </div>
  );
}

export default function Workspace() {
  const [overview, setOverview] = useState<Overview | null>(null);
  const [exercise, setExercise] = useState("");
  const [language, setLanguage] = useState("");
  const [error, setError] = useState("");
  const [attempt, setAttempt] = useState(0);
  const [guest, setGuest] = useState(false);

  useEffect(() => {
    let active = true;
    request<Overview>()
      .then((result) => {
        if (!active) return;
        setOverview(result);
        setExercise(result.exercises[0].id);
        setLanguage(result.preferred_language);
      })
      .catch((problem) => {
        if (!active) return;
        if (
          problem instanceof WorkspaceError &&
          (problem.status === 401 || problem.status === 403)
        )
          setGuest(true);
        else setError("Could not load the coding workspace.");
      });
    return () => {
      active = false;
    };
  }, [attempt]);

  const path = `/${exercise}/${language}`;
  return (
    <>
      <div className="intro">
        <p className="overline">Student workspace</p>
        <h1>Coding workspace</h1>
        <p>Write a solution and trace it against the supplied examples.</p>
      </div>
      {guest ? (
        <Panel title="A student account is required">
          <a href="#account">Open account settings</a>
        </Panel>
      ) : error ? (
        <Panel title="Workspace unavailable">
          <p role="alert">{error}</p>
          <button
            onClick={() => {
              setError("");
              setAttempt((value) => value + 1);
            }}
          >
            Retry workspace
          </button>
        </Panel>
      ) : !overview ? (
        <p role="status">Loading workspace…</p>
      ) : (
        <>
          <div className="workspace-selectors">
            <label>
              Exercise{" "}
              <select
                value={exercise}
                onChange={(event) => setExercise(event.target.value)}
              >
                {overview.exercises.map((item) => (
                  <option value={item.id} key={item.id}>
                    {item.title}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Code language{" "}
              <select
                value={language}
                onChange={(event) => setLanguage(event.target.value)}
              >
                {overview.languages.map(([id, name]) => (
                  <option value={id} key={id}>
                    {name}
                  </option>
                ))}
              </select>
            </label>
          </div>
          <EditorSession
            key={path}
            overview={overview}
            path={path}
            language={language}
          />
        </>
      )}
    </>
  );
}
