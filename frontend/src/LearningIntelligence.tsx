import { useEffect, useState, type FormEvent } from "react";
import { Panel } from "./components";

type Profile = {
  csrf_token: string;
  personalized_analysis: boolean;
  teaching_style: string;
  styles: string[];
  skills: {
    id: string;
    label: string;
    score: number;
    evidence_count: number;
    algorithm_version: string;
  }[];
  patterns: { outcome: string; count: number }[];
  hints: {
    requests: number;
    levels: Record<string, number>;
    exercises: { exercise: string; requests: number; full_attempts: number }[];
  };
  recommendations: { title: string; reason: string; href: string }[];
  recent: { kind: string; origin: string; occurred_at: string }[];
};

async function requestProfile(
  path = "",
  method = "GET",
  csrf?: string,
  body?: object,
): Promise<Profile> {
  const response = await fetch("/api/v1/learning" + path, {
    method,
    credentials: "same-origin",
    signal: AbortSignal.timeout(15000),
    headers: {
      ...(csrf ? { "X-CSRF-Token": csrf } : {}),
      ...(body ? { "Content-Type": "application/json" } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  const payload = await response.json();
  if (!response.ok) throw new Error(payload.error?.message ?? "Request failed.");
  return payload as Profile;
}

function readable(value: string) {
  return value.replaceAll("_", " ").replaceAll("-", " ");
}

export default function LearningIntelligence() {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [pending, setPending] = useState(true);
  const [error, setError] = useState("");
  const [status, setStatus] = useState("");
  const [style, setStyle] = useState("guided");
  const [reload, setReload] = useState(0);

  useEffect(() => {
    let active = true;
    setPending(true);
    setError("");
    async function load() {
      try {
        let data = await requestProfile();
        if (!active) return;
        if (data.personalized_analysis)
          data = await requestProfile("/refresh", "POST", data.csrf_token);
        if (active) {
          setProfile(data);
          setStyle(data.teaching_style);
        }
      } catch (problem) {
        if (active)
          setError(problem instanceof Error ? problem.message : "Could not load insights.");
      } finally {
        if (active) setPending(false);
      }
    }
    void load();
    return () => {
      active = false;
    };
  }, [reload]);

  async function save(body: object) {
    if (!profile) return;
    setPending(true);
    setError("");
    setStatus("");
    try {
      const data = await requestProfile("/preferences", "PUT", profile.csrf_token, body);
      setProfile(data);
      setStyle(data.teaching_style);
      setStatus("Learning preferences saved.");
    } catch (problem) {
      setError(problem instanceof Error ? problem.message : "Could not save preferences.");
    } finally {
      setPending(false);
    }
  }

  function saveStyle(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void save({ teaching_style: style });
  }

  return (
    <>
      <div className="intro">
        <p className="overline">Student workspace</p>
        <h1>Learning insights</h1>
        <p>Review your learning evidence and choose how the mentor teaches you.</p>
      </div>
      {pending && <p role="status">Loading learning insights…</p>}
      {error && (
        <p role="alert">
          {error}{" "}
          <button disabled={pending} onClick={() => setReload((value) => value + 1)}>
            Retry
          </button>
        </p>
      )}
      {status && <p role="status">{status}</p>}
      {!profile && error && <a href="#account">Open your account</a>}
      {profile && (
        <div className="lesson-flow grid gap-5">
          <Panel title="Your preferences">
            <p>
              Personalized analysis uses baseline results, lesson quizzes, full judge
              results, external progress and mentor hint requests. Turning it off
              removes derived insights and hint counts.
            </p>
            <p>Personalized analysis is {profile.personalized_analysis ? "on" : "off"}.</p>
            <button
              disabled={pending}
              onClick={() => void save({ personalized_analysis: !profile.personalized_analysis })}
            >
              {profile.personalized_analysis ? "Turn analysis off" : "Enable personalized analysis"}
            </button>
            <form className="account-form" onSubmit={saveStyle}>
              <label>
                Teaching style
                <select value={style} disabled={pending} onChange={(e) => setStyle(e.target.value)}>
                  {profile.styles.map((item) => <option key={item} value={item}>{item}</option>)}
                </select>
              </label>
              <button disabled={pending || style === profile.teaching_style}>Save style</button>
            </form>
          </Panel>
          {profile.personalized_analysis && (
            <>
              <Panel title="Skill estimates">
                <p>Scores summarize recorded observations. Full judge results carry more weight.</p>
                {profile.skills.length ? (
                  <ul>{profile.skills.map((skill) => (
                    <li key={skill.id}>
                      {skill.label} · {skill.score}% · {skill.evidence_count} observations
                    </li>
                  ))}</ul>
                ) : <p>No skill observations yet.</p>}
              </Panel>
              <Panel title="Suggested next steps">
                <ol>{profile.recommendations.map((item) => (
                  <li key={item.title}><a href={item.href}>{item.title}</a><p>{item.reason}</p></li>
                ))}</ol>
              </Panel>
              <Panel title="Practice patterns">
                {profile.patterns.length ? (
                  <ul>{profile.patterns.map((item) => (
                    <li key={item.outcome}>{readable(item.outcome)} · {item.count}</li>
                  ))}</ul>
                ) : <p>No full-judge errors recorded.</p>}
                <h3>Hint use</h3>
                <p>{profile.hints.requests} mentor hint requests recorded.</p>
                <ul>{profile.hints.exercises.map((item) => (
                  <li key={item.exercise}>
                    {readable(item.exercise)} · {item.requests} hints · {item.full_attempts} full attempts
                  </li>
                ))}</ul>
              </Panel>
              <Panel title="Recent evidence">
                {profile.recent.length ? (
                  <ul>{profile.recent.map((item, index) => (
                    <li key={index}>{readable(item.kind)} · {item.origin} · {item.occurred_at.slice(0, 10)}</li>
                  ))}</ul>
                ) : <p>No evidence recorded yet.</p>}
              </Panel>
            </>
          )}
        </div>
      )}
      <p><a href="#student">Return to learning desk</a></p>
    </>
  );
}
