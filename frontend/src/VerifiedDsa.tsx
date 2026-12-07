import { useEffect, useState } from "react";
import { Panel } from "./components";

type Progress = "not_started" | "attempted" | "self_reported";
type Pattern = {
  id: string;
  topic: string;
  name: string;
  recognize: string;
  invariant: string;
  trace: string;
  cost: string;
  pitfall: string;
};
type Problem = {
  title: string;
  version_id: string;
  platform_id: number;
  pattern: string;
  difficulty: string;
  publisher: string;
  url: string;
  progress: Progress;
};
type Source = {
  key: string;
  name: string;
  kind: string;
  url: string;
  scope: string;
};
type Catalog = {
  release: string;
  reviewed_on: string;
  patterns: Pattern[];
  sources: Source[];
  problems: Problem[];
  csrf_token: string;
};

const progressLabels: Record<Progress, string> = {
  not_started: "Not started",
  attempted: "Attempted",
  self_reported: "Self-reported complete",
};
const sourceKinds: Record<string, string> = {
  sheet: "Practice sheet",
  study_plan: "Study plan",
  tutorial: "Tutorial",
};

class CatalogError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
  }
}

async function request<T>(path = "", options: RequestInit = {}): Promise<T> {
  const response = await fetch("/api/v1/dsa" + path, {
    ...options,
    credentials: "same-origin",
    signal: AbortSignal.timeout(10000),
  });
  const data = await response.json();
  if (!response.ok)
    throw new CatalogError(
      data.error?.message ?? "DSA request failed.",
      response.status,
    );
  return data as T;
}

function Guide({ pattern }: { pattern: Pattern }) {
  return (
    <Panel title={pattern.name}>
      <p>{pattern.recognize}</p>
      <dl className="pattern-guide">
        <dt>What to keep true</dt>
        <dd>{pattern.invariant}</dd>
        <dt>Walk through an example</dt>
        <dd>{pattern.trace}</dd>
        <dt>Typical cost</dt>
        <dd>{pattern.cost}</dd>
        <dt>Common mistake</dt>
        <dd>{pattern.pitfall}</dd>
      </dl>
    </Panel>
  );
}

export default function VerifiedDsa() {
  const [catalog, setCatalog] = useState<Catalog | null>(null);
  const [pattern, setPattern] = useState("");
  const [difficulty, setDifficulty] = useState("");
  const [search, setSearch] = useState("");
  const [onlyOpen, setOnlyOpen] = useState(false);
  const [pending, setPending] = useState("");
  const [loading, setLoading] = useState(true);
  const [status, setStatus] = useState(0);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [retry, setRetry] = useState(0);

  function fail(problem: unknown) {
    setStatus(problem instanceof CatalogError ? problem.status : 0);
    setError(
      problem instanceof CatalogError
        ? problem.message
        : "Could not reach the DSA catalog.",
    );
  }

  useEffect(() => {
    let active = true;
    request<Catalog>()
      .then((result) => {
        if (active) setCatalog(result);
      })
      .catch((problem) => {
        if (active) fail(problem);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [retry]);

  async function update(problem: Problem, progress: Progress) {
    if (!catalog || pending) return;
    setPending(problem.version_id);
    setMessage("");
    setError("");
    try {
      const saved = await request<{ version_id: string; progress: Progress }>(
        "/progress/" + problem.version_id,
        {
          method: "PUT",
          headers: {
            "Content-Type": "application/json",
            "X-CSRF-Token": catalog.csrf_token,
          },
          body: JSON.stringify({ status: progress }),
        },
      );
      setCatalog(
        (current) =>
          current && {
            ...current,
            problems: current.problems.map((item) =>
              item.version_id === saved.version_id
                ? { ...item, progress: saved.progress }
                : item,
            ),
          },
      );
      setMessage(problem.title + " progress saved.");
    } catch (problem) {
      fail(problem);
    } finally {
      setPending("");
    }
  }

  const activePattern = catalog?.patterns.find((item) => item.id === pattern);
  const filtered =
    catalog?.problems.filter(
      (item) =>
        (!pattern || item.pattern === pattern) &&
        (!difficulty || item.difficulty === difficulty) &&
        (!onlyOpen || item.progress !== "self_reported") &&
        item.title.toLowerCase().includes(search.trim().toLowerCase()),
    ) ?? [];
  const done =
    catalog?.problems.filter((item) => item.progress === "self_reported")
      .length ?? 0;

  return (
    <>
      <div className="intro">
        <p className="overline">Student workspace</p>
        <h1>Verified DSA practice</h1>
        <p>
          Learn when to use a pattern, then practice on the publisher’s site.
        </p>
      </div>
      {status === 401 || status === 403 ? (
        <Panel
          title={
            status === 401 ? "Sign in to continue" : "Student access required"
          }
        >
          <a href="#account">Open account settings</a>
        </Panel>
      ) : (
        <>
          {message && <p role="status">{message}</p>}
          {error && <p role="alert">{error}</p>}
          {!catalog && !loading && (
            <button
              type="button"
              onClick={() => {
                setLoading(true);
                setError("");
                setStatus(0);
                setRetry((value) => value + 1);
              }}
            >
              Reload catalog
            </button>
          )}
          {loading && <p role="status">Loading catalog…</p>}
          {catalog && (
            <div className="dsa-layout grid gap-5">
              <Panel title="Find a problem">
                <div className="dsa-filters">
                  <label>
                    Search titles
                    <input
                      type="search"
                      value={search}
                      onChange={(e) => setSearch(e.target.value)}
                    />
                  </label>
                  <label>
                    Topic and pattern
                    <select
                      value={pattern}
                      onChange={(e) => setPattern(e.target.value)}
                    >
                      <option value="">All patterns</option>
                      {catalog.patterns.map((item) => (
                        <option key={item.id} value={item.id}>
                          {item.topic} · {item.name}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label>
                    Difficulty
                    <select
                      value={difficulty}
                      onChange={(e) => setDifficulty(e.target.value)}
                    >
                      <option value="">All difficulties</option>
                      <option value="easy">Easy</option>
                      <option value="medium">Medium</option>
                      <option value="hard">Hard</option>
                    </select>
                  </label>
                  <label className="answer">
                    <input
                      type="checkbox"
                      checked={onlyOpen}
                      onChange={(e) => setOnlyOpen(e.target.checked)}
                    />
                    Hide self-reported completions
                  </label>
                </div>
                <p role="status">
                  {filtered.length} of {catalog.problems.length} problems shown.{" "}
                  {done} self-reported complete.
                </p>
              </Panel>
              {activePattern && <Guide pattern={activePattern} />}
              <Panel title="External practice">
                <p>
                  Progress here is self-reported. Problem statements and
                  submissions stay on the publisher’s site.
                </p>
                {filtered.length ? (
                  <ul className="dsa-problems">
                    {filtered.map((problem) => (
                      <li key={problem.version_id}>
                        <div>
                          <h3>
                            <a
                              href={problem.url}
                              target="_blank"
                              rel="noopener noreferrer"
                            >
                              {problem.title}
                              <span className="sr-only">
                                {" "}
                                on {problem.publisher} (opens in a new tab)
                              </span>
                            </a>
                          </h3>
                          <p>
                            {problem.publisher} #{problem.platform_id} ·{" "}
                            {problem.difficulty} ·{" "}
                            {
                              catalog.patterns.find(
                                (item) => item.id === problem.pattern,
                              )?.name
                            }
                          </p>
                        </div>
                        <label>
                          My progress
                          <select
                            aria-label={problem.title + " progress"}
                            value={problem.progress}
                            disabled={Boolean(pending)}
                            onChange={(event) =>
                              void update(
                                problem,
                                event.target.value as Progress,
                              )
                            }
                          >
                            {Object.entries(progressLabels).map(
                              ([value, label]) => (
                                <option key={value} value={value}>
                                  {label}
                                </option>
                              ),
                            )}
                          </select>
                        </label>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p>No problems match these filters.</p>
                )}
              </Panel>
              <Panel title="Source references">
                <p>
                  Public pages reviewed {catalog.reviewed_on}. Some publishers
                  also offer paid features.
                </p>
                <ul className="dsa-sources">
                  {catalog.sources.map((source) => (
                    <li key={source.key}>
                      <a
                        href={source.url}
                        target="_blank"
                        rel="noopener noreferrer"
                      >
                        {source.name}
                        <span className="sr-only"> (opens in a new tab)</span>
                      </a>
                      <p>
                        {sourceKinds[source.kind]} · {source.scope}
                      </p>
                    </li>
                  ))}
                </ul>
              </Panel>
            </div>
          )}
        </>
      )}
    </>
  );
}
