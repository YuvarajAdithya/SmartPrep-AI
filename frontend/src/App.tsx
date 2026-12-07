import { useEffect, useRef, useState } from "react";
import { stages } from "./roadmap";
import { Panel, ServicePanel, ThemePicker } from "./components";

function Roadmap() {
  return (
    <section id="roadmap" className="roadmap">
      <h2>Project roadmap</h2>
      <ol>
        {stages.map((name, i) => (
          <li key={name} aria-current={i === 1 ? "step" : undefined}>
            <span className="index">{String(i + 1).padStart(2, "0")}</span>
            <span>{name}</span>
            <small>
              {i === 0 ? "Verified" : i === 1 ? "Under review" : "Planned"}
            </small>
          </li>
        ))}
      </ol>
    </section>
  );
}

function StudentWorkspace() {
  return (
    <>
      <div className="intro">
        <p className="overline">Student workspace</p>
        <h1>Learning desk</h1>
        <p>Your local workspace for programming and DSA practice.</p>
      </div>
      <div className="columns grid gap-5">
        <section className="feature" id="foundation">
          <h2>Your learning path</h2>
          <p>
            Start with programming fundamentals, then work through DSA patterns
            and guided practice.
          </p>
          <a className="action" href="#roadmap">
            Explore the 15-stage plan <span aria-hidden="true">↓</span>
          </a>
          <small>Accounts arrive in Stage 3</small>
        </section>
        <ServicePanel />
      </div>
      <Roadmap />
    </>
  );
}
function AdminWorkspace() {
  return (
    <>
      <div className="intro">
        <p className="overline">Admin workspace</p>
        <h1>Operations overview</h1>
        <p>
          Inspect local services and the scope of upcoming administration tools.
        </p>
      </div>
      <div className="columns grid gap-5">
        <ServicePanel />
        <Panel title="Administration access">
          <p>
            This preview shows public service health. Account roles arrive in
            Stage 3. Content review and user management are planned for Stage
            14.
          </p>
          <a href="#roadmap">View the project roadmap →</a>
        </Panel>
      </div>
    </>
  );
}
function readView() {
  const hash = window.location.hash;
  if (hash === "#admin") return "admin";
  if (["", "#student", "#main", "#foundation", "#roadmap"].includes(hash))
    return "student";
  return "missing";
}
export default function App() {
  const [view, setView] = useState(readView);
  const main = useRef<HTMLElement>(null);
  useEffect(() => {
    function navigate() {
      setView(readView());
    }
    window.addEventListener("hashchange", navigate);
    return () => window.removeEventListener("hashchange", navigate);
  }, []);
  useEffect(() => {
    document.title =
      (view === "admin"
        ? "Operations overview"
        : view === "student"
          ? "Learning desk"
          : "Page unavailable") + " · SmartPrep AI";
    if (window.location.hash === "#roadmap")
      document.getElementById("roadmap")?.scrollIntoView();
    else if (window.location.hash) main.current?.focus();
  }, [view]);
  return (
    <>
      <a
        className="skip"
        href="#main"
        onClick={(e) => {
          e.preventDefault();
          main.current?.focus();
        }}
      >
        Skip to content
      </a>
      <header>
        <div className="bar flex flex-wrap items-center gap-4">
          <a className="brand" href="#student">
            <span aria-hidden="true">S</span> SmartPrep AI
          </a>
          <nav aria-label="Workspaces">
            <a
              href="#student"
              aria-current={view === "student" ? "page" : undefined}
            >
              Student
            </a>
            <a
              href="#admin"
              aria-current={view === "admin" ? "page" : undefined}
            >
              Admin
            </a>
          </nav>
          <ThemePicker />
        </div>
      </header>
      <main ref={main} id="main" tabIndex={-1}>
        {view === "student" ? (
          <StudentWorkspace />
        ) : view === "admin" ? (
          <AdminWorkspace />
        ) : (
          <Panel title="Workspace unavailable">
            <h1>Page not found</h1>
            <a href="#student">Return to learning desk</a>
          </Panel>
        )}
      </main>
    </>
  );
}
