import { useEffect, useRef, useState, type FormEvent } from "react";
import { Panel } from "./components";

type Tracks = {
  tracks: [string, string][];
  preferred_language: string;
  csrf_token: string;
};
type Module = {
  id: string;
  title: string;
  objective: string;
  status: "locked" | "available" | "in_progress" | "completed";
  prerequisite: string | null;
  best_correct: number | null;
  total: number;
};
type Track = {
  language: string;
  title: string;
  lessons: Module[];
  completed: number;
};
type Example = { code: string; output: string };
type QuizQuestion = { id: string; prompt: string; choices: string[] };
type Lesson = Module & {
  content_version: string;
  explanation: string;
  example: Example;
  exercise: Example & { prompt: string; hint: string };
  quiz: QuizQuestion[];
};
type QuizResult = {
  correct: number;
  total: number;
  passed: boolean;
  completed: boolean;
  review: { id: string; correct: boolean; explanation: string }[];
};

const labels: Record<Module["status"], string> = {
  locked: "Locked",
  available: "Available",
  in_progress: "In progress",
  completed: "Completed",
};

class CurriculumError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
  }
}

async function load<T>(path: string, init: RequestInit = {}): Promise<T> {
  const response = await fetch("/api/v1/curriculum" + path, {
    ...init,
    credentials: "same-origin",
    signal: AbortSignal.timeout(10000),
  });
  const payload = await response.json();
  if (!response.ok)
    throw new CurriculumError(
      payload.error?.message ?? "Curriculum request failed.",
      response.status,
    );
  return payload;
}

function CodeExample({ value }: { value: Example }) {
  return (
    <>
      <pre className="lesson-code" aria-label="Code example" tabIndex={0}>
        <code>{value.code}</code>
      </pre>
      <p>
        Expected output <samp>{value.output}</samp>
      </p>
    </>
  );
}

function LessonView({
  lesson,
  pending,
  feedback,
  submit,
}: {
  lesson: Lesson;
  pending: boolean;
  feedback: QuizResult | null;
  submit: (answers: Record<string, number>) => void;
}) {
  function answer(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const values = new FormData(event.currentTarget);
    submit(
      Object.fromEntries(
        lesson.quiz.map((question) => [
          question.id,
          Number(values.get(question.id)),
        ]),
      ),
    );
  }

  return (
    <div className="lesson-flow grid gap-5">
      <Panel title={lesson.title}>
        <p>{lesson.explanation}</p>
        <h3>Worked example</h3>
        <CodeExample value={lesson.example} />
      </Panel>
      <Panel title="Practice exercise">
        <p>{lesson.exercise.prompt}</p>
        <details className="question">
          <summary>Show a hint</summary>
          <p>{lesson.exercise.hint}</p>
        </details>
        <details className="question">
          <summary>Compare with a worked solution</summary>
          <CodeExample value={lesson.exercise} />
        </details>
      </Panel>
      <Panel title="Lesson quiz">
        <p>Answer both questions correctly to complete this lesson.</p>
        <form onSubmit={answer}>
          {lesson.quiz.map((question, index) => (
            <fieldset className="question" key={question.id}>
              <legend>
                {index + 1}. {question.prompt}
              </legend>
              {question.choices.map((choice, choiceIndex) => (
                <label key={choice} className="answer">
                  <input
                    type="radio"
                    required
                    name={question.id}
                    value={choiceIndex}
                  />
                  {choice}
                </label>
              ))}
            </fieldset>
          ))}
          <button type="submit" disabled={pending}>
            Check quiz answers
          </button>
        </form>
        {feedback && (
          <div className="quiz-feedback">
            <p role="status">
              <strong>
                {feedback.correct} of {feedback.total} correct.
              </strong>{" "}
              {feedback.passed
                ? "Lesson complete."
                : feedback.completed
                  ? "Your previous completion is saved."
                  : "Review your answers and try again."}
            </p>
            <ul>
              {feedback.review.map((item, i) => (
                <li key={item.id}>
                  Question {i + 1}: {item.correct ? "Correct." : "Review."}{" "}
                  {item.explanation}
                </li>
              ))}
            </ul>
          </div>
        )}
      </Panel>
    </div>
  );
}

export default function Curriculum() {
  const [tracks, setTracks] = useState<Tracks | null>(null);
  const [language, setLanguage] = useState("");
  const [track, setTrack] = useState<Track | null>(null);
  const [lesson, setLesson] = useState<Lesson | null>(null);
  const [pending, setPending] = useState(true);
  const [error, setError] = useState("");
  const [status, setStatus] = useState(0);
  const [feedback, setFeedback] = useState<QuizResult | null>(null);
  const [suggestion, setSuggestion] = useState("");
  const [refresh, setRefresh] = useState(0);
  const detail = useRef<HTMLDivElement>(null);

  function failure(problem: unknown) {
    setStatus(problem instanceof CurriculumError ? problem.status : 0);
    setError(
      problem instanceof CurriculumError
        ? problem.message
        : "Could not reach the curriculum. Try again.",
    );
  }

  useEffect(() => {
    let active = true;
    load<Tracks>("")
      .then((result) => {
        if (active) {
          setTracks(result);
          setLanguage((current) =>
            result.tracks.some(([id]) => id === current)
              ? current
              : result.preferred_language,
          );
        }
      })
      .catch((problem) => {
        if (active) failure(problem);
      })
      .finally(() => {
        if (active) setPending(false);
      });
    return () => {
      active = false;
    };
  }, [refresh]);

  useEffect(() => {
    if (!language) return;
    let active = true;
    setPending(true);
    load<Track>("/" + language)
      .then(async (result) => {
        if (!active) return;
        setTrack(result);
        const requested = new URLSearchParams(window.location.hash.split("?")[1]).get("lesson");
        const target = result.lessons.find((item) => item.id === requested);
        const module = target?.status === "locked"
          ? result.lessons.find((item) => item.status === "available" || item.status === "in_progress")
          : target;
        setSuggestion(target?.status === "locked" ? `Complete the earlier lessons to reach ${target.title}.` : "");
        if (module) {
          const detail = await load<Lesson>(`/${language}/${module.id}`);
          if (active) setLesson(detail);
        }
      })
      .catch((problem) => {
        if (active) failure(problem);
      })
      .finally(() => {
        if (active) setPending(false);
      });
    return () => {
      active = false;
    };
  }, [language, refresh]);

  async function open(module: Module) {
    setPending(true);
    setError("");
    setFeedback(null);
    try {
      setLesson(await load<Lesson>(`/${language}/${module.id}`));
      requestAnimationFrame(() => detail.current?.focus());
    } catch (problem) {
      failure(problem);
    } finally {
      setPending(false);
    }
  }

  async function checkQuiz(answers: Record<string, number>) {
    if (!tracks || !lesson || pending) return;
    setError("");
    setPending(true);
    try {
      const result = await load<QuizResult>(`/${language}/${lesson.id}/quiz`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRF-Token": tracks.csrf_token,
        },
        body: JSON.stringify({
          content_version: lesson.content_version,
          answers,
        }),
      });
      setFeedback(result);
      setTrack(await load<Track>("/" + language));
    } catch (problem) {
      failure(problem);
    } finally {
      setPending(false);
    }
  }

  const accessDenied = status === 401 || status === 403;
  const chosenTrack = track?.language === language ? track : null;
  return (
    <>
      <div className="intro">
        <p className="overline">Student workspace</p>
        <h1>Programming fundamentals</h1>
        <p>
          Work through short lessons, try the exercises, and use each quiz to
          check your understanding.
        </p>
      </div>
      {accessDenied ? (
        <Panel
          title={
            status === 401 ? "Sign in to continue" : "Student access required"
          }
        >
          <a href="#account">Open account settings</a>
        </Panel>
      ) : (
        <>
          {error && (
            <>
              <p role="alert">{error}</p>
              <button
                disabled={pending}
                onClick={() => {
                  setError("");
                  setPending(true);
                  setRefresh((value) => value + 1);
                }}
              >
                Retry curriculum
              </button>
            </>
          )}
          {tracks && (
            <div className="course-toolbar">
              <label>
                Language track{" "}
                <select
                  value={language}
                  disabled={pending}
                  onChange={(event) => {
                    setLesson(null);
                    setFeedback(null);
                    setSuggestion("");
                    setError("");
                    setLanguage(event.target.value);
                  }}
                >
                  {tracks.tracks.map(([id, name]) => (
                    <option value={id} key={id}>
                      {name}
                    </option>
                  ))}
                </select>
              </label>
              {chosenTrack && (
                <p role="status">
                  {chosenTrack.completed} of {chosenTrack.lessons.length}{" "}
                  lessons complete
                </p>
              )}
            </div>
          )}
          {pending && !chosenTrack && <p role="status">Loading curriculum…</p>}
          {suggestion && <p role="status">{suggestion}</p>}
          {chosenTrack && (
            <div className="course-layout grid gap-5">
              <Panel title={chosenTrack.title + " lessons"}>
                <ol className="module-list">
                  {chosenTrack.lessons.map((module) => (
                    <li key={module.id}>
                      <button
                        type="button"
                        disabled={pending || module.status === "locked"}
                        aria-current={
                          lesson?.id === module.id ? "step" : undefined
                        }
                        onClick={() => void open(module)}
                      >
                        {module.title}
                      </button>
                      <p>
                        {labels[module.status]}
                        {module.status === "locked" &&
                          " · After " + module.prerequisite}
                      </p>
                      {module.best_correct !== null && (
                        <p>
                          Best quiz score: {module.best_correct} of{" "}
                          {module.total}
                        </p>
                      )}
                    </li>
                  ))}
                </ol>
              </Panel>
              <div ref={detail} tabIndex={-1}>
                {lesson ? (
                  <LessonView
                    key={lesson.id}
                    lesson={lesson}
                    pending={pending}
                    feedback={feedback}
                    submit={(answers) => void checkQuiz(answers)}
                  />
                ) : (
                  <Panel title="Choose an available lesson">
                    <p>Start at the beginning or revisit a completed lesson.</p>
                  </Panel>
                )}
              </div>
            </div>
          )}
        </>
      )}
    </>
  );
}
