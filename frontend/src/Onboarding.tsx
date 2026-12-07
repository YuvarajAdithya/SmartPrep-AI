import { useEffect, useRef, useState, type FormEvent } from "react";
import { Panel } from "./components";

type Field = "language" | "goal" | "experience";
type Setup = Record<Field, string> & {
  assessment_id: string;
  question_version: string;
};
type Question = { id: string; prompt: string; code: string; choices: string[] };
type Baseline = {
  correct: number;
  total: number;
  skills: { id: string; label: string; correct: number; total: number }[];
  items: {
    id: string;
    selected: number;
    correct: number;
    explanation: string;
  }[];
};
type State = {
  csrf_token: string;
  choices: Record<Field, [string, string][]>;
  personalized_analysis: boolean;
  setup: Setup | null;
  questions: Question[];
  result: Baseline | null;
  recommendation: { title: string; reason: string; activity: string } | null;
};
const fields: { id: Field; label: string }[] = [
  { id: "language", label: "Programming language" },
  { id: "goal", label: "Learning goal" },
  { id: "experience", label: "Coding experience" },
];

class AssessmentError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
  }
}

async function requestState(
  path = "",
  method = "GET",
  body?: object,
  csrf?: string,
) {
  const response = await fetch("/api/v1/onboarding" + path, {
    method,
    credentials: "same-origin",
    signal: AbortSignal.timeout(10000),
    headers: {
      ...(body ? { "Content-Type": "application/json" } : {}),
      ...(csrf ? { "X-CSRF-Token": csrf } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  const payload = await response.json();
  if (!response.ok)
    throw new AssessmentError(
      payload.error?.message ?? "Request failed.",
      response.status,
    );
  return payload as State;
}

function SetupForm({
  state,
  pending,
  save,
  cancel,
}: {
  state: State;
  pending: boolean;
  save: (data: Record<Field, string>) => void;
  cancel?: () => void;
}) {
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    save({
      language: String(form.get("language")),
      goal: String(form.get("goal")),
      experience: String(form.get("experience")),
    });
  }
  return (
    <Panel title="Choose your starting point">
      <form className="account-form" onSubmit={submit}>
        {fields.map(({ id, label }) => (
          <label key={id}>
            {label}
            <select name={id} defaultValue={state.setup?.[id] ?? ""} required>
              <option value="" disabled>
                Select an option
              </option>
              {state.choices[id].map(([value, name]) => (
                <option key={value} value={value}>
                  {name}
                </option>
              ))}
            </select>
          </label>
        ))}
        {state.result && (
          <p>
            Changing language starts a new baseline and replaces the previous
            result.
          </p>
        )}
        <button disabled={pending}>Save learning setup</button>
        {cancel && (
          <button type="button" disabled={pending} onClick={cancel}>
            Cancel changes
          </button>
        )}
      </form>
    </Panel>
  );
}

function Questions({
  questions,
  pending,
  submit,
}: {
  questions: Question[];
  pending: boolean;
  submit: (answers: Record<string, number>) => void;
}) {
  return (
    <Panel title="Baseline assessment">
      <p>Read each code sample and choose one answer. There is no timer.</p>
      <form
        onSubmit={(event) => {
          event.preventDefault();
          const form = new FormData(event.currentTarget);
          submit(
            Object.fromEntries(
              questions.map((question) => [
                question.id,
                Number(form.get(question.id)),
              ]),
            ),
          );
        }}
      >
        {questions.map((question, index) => (
          <fieldset className="question" key={question.id}>
            <legend>
              {index + 1}. {question.prompt}
            </legend>
            <pre>
              <code>{question.code}</code>
            </pre>
            {question.choices.map((choice, choiceIndex) => (
              <label className="answer" key={choice}>
                <input
                  type="radio"
                  name={question.id}
                  value={choiceIndex}
                  required
                />
                <code>{choice}</code>
              </label>
            ))}
          </fieldset>
        ))}
        <button disabled={pending}>Submit assessment</button>
      </form>
    </Panel>
  );
}

function Results({ state, result }: { state: State; result: Baseline }) {
  return (
    <>
      <Panel title="Your baseline result">
        <p className="baseline-score">
          {result.correct} of {result.total} correct
        </p>
        <p>
          These results describe this short assessment. Use them to choose what
          to practice next.
        </p>
        <dl>
          {result.skills.map((skill) => (
            <div className="service" key={skill.id}>
              <dt>{skill.label}</dt>
              <dd>
                {skill.correct} of {skill.total}
              </dd>
            </div>
          ))}
        </dl>
      </Panel>
      {state.recommendation && (
        <Panel title="Recommended next step">
          <h3>{state.recommendation.title}</h3>
          <p>{state.recommendation.activity}</p>
          <p>{state.recommendation.reason}</p>
          <p>
            <a href="#fundamentals">Open programming fundamentals</a>
          </p>
          {!state.personalized_analysis && (
            <p>
              <a href="#account">Manage personalization in Account</a>
            </p>
          )}
        </Panel>
      )}
      <Panel title="Review your answers">
        {result.items.map((item, i) => {
          const question = state.questions.find((q) => q.id === item.id);
          return (
            <details className="question" key={item.id}>
              <summary>
                Question {i + 1} ·{" "}
                {item.selected === item.correct ? "Correct" : "Review"}
              </summary>
              {question && (
                <>
                  <p>{question.prompt}</p>
                  <pre>
                    <code>{question.code}</code>
                  </pre>
                  <p>Your choice: {question.choices[item.selected]}</p>
                  <p>Correct choice: {question.choices[item.correct]}</p>
                </>
              )}
              <p>{item.explanation}</p>
            </details>
          );
        })}
      </Panel>
    </>
  );
}

export default function Onboarding() {
  const [state, setState] = useState<State | null>(null);
  const [pending, setPending] = useState(true);
  const [status, setStatus] = useState<number>();
  const [error, setError] = useState("");
  const [editing, setEditing] = useState(false);
  const [refresh, setRefresh] = useState(0);
  const content = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let active = true;
    requestState()
      .then((result) => {
        if (active) setState(result);
      })
      .catch((failure) => {
        if (active) {
          setStatus(failure.status);
          setError("Could not load your learning setup.");
        }
      })
      .finally(() => {
        if (active) setPending(false);
      });
    return () => {
      active = false;
    };
  }, [refresh]);

  async function save(path: string, method: string, body: object) {
    if (!state || pending) return;
    setPending(true);
    setError("");
    setStatus(undefined);
    try {
      setState(await requestState(path, method, body, state.csrf_token));
      setEditing(false);
      requestAnimationFrame(() => content.current?.focus());
    } catch (failure) {
      if (failure instanceof AssessmentError) {
        setStatus(failure.status);
        setError(failure.message);
        if (failure.status === 401 || failure.status === 403) setState(null);
      } else {
        setError("Could not save. Check your connection and try again.");
      }
    } finally {
      setPending(false);
    }
  }

  function reload() {
    setPending(true);
    setStatus(undefined);
    setError("");
    setRefresh((value) => value + 1);
  }

  const setup = state?.setup;
  return (
    <>
      <div className="intro">
        <p className="overline">Student workspace</p>
        <h1>Learning setup</h1>
        <p>
          Choose a goal and complete a short assessment to find a starting
          point.
        </p>
      </div>
      {error && status !== 401 && status !== 403 && <p role="alert">{error}</p>}
      {status === 409 && (
        <button onClick={reload} disabled={pending}>
          Reload assessment
        </button>
      )}
      {state === null ? (
        status === 401 ? (
          <Panel title="Sign in to continue">
            <a href="#account">Open account settings</a>
          </Panel>
        ) : status === 403 ? (
          <Panel title="Student access required">
            <p>The assessment is available to student accounts.</p>
            <a href="#account">Open account settings</a>
          </Panel>
        ) : pending ? (
          <p role="status">Loading assessment…</p>
        ) : (
          <button onClick={reload}>Try again</button>
        )
      ) : (
        <div className="assessment-flow grid gap-5" ref={content} tabIndex={-1}>
          {!setup || editing ? (
            <SetupForm
              state={state}
              pending={pending}
              save={(data) => void save("/setup", "PUT", data)}
              cancel={setup ? () => setEditing(false) : undefined}
            />
          ) : (
            <>
              <Panel title="Your learning preferences">
                <dl>
                  {fields.map(({ id, label }) => (
                    <div className="service" key={id}>
                      <dt>{label}</dt>
                      <dd>
                        {
                          state.choices[id].find(
                            ([value]) => value === setup[id],
                          )?.[1]
                        }
                      </dd>
                    </div>
                  ))}
                </dl>
                <button disabled={pending} onClick={() => setEditing(true)}>
                  Edit setup
                </button>
              </Panel>
              {state.result ? (
                <Results state={state} result={state.result} />
              ) : state.questions.length > 0 ? (
                <Questions
                  key={setup.assessment_id}
                  questions={state.questions}
                  pending={pending}
                  submit={(answers) =>
                    void save("/assessment", "POST", {
                      assessment_id: setup.assessment_id,
                      answers,
                    })
                  }
                />
              ) : (
                <p>This assessment version has been replaced.</p>
              )}
              {(state.result || !state.questions.length) && (
                <div>
                  <p>Starting a new attempt clears the displayed result.</p>
                  <button
                    disabled={pending}
                    onClick={() =>
                      void save("/retake", "POST", {
                        assessment_id: setup.assessment_id,
                      })
                    }
                  >
                    Start a new attempt
                  </button>
                </div>
              )}
            </>
          )}
        </div>
      )}
    </>
  );
}
