import { useEffect, useRef, useState } from "react";
import { stages } from "./roadmap";
import { Panel, ServicePanel, ThemePicker } from "./components";
import { Account, AdminAccess } from "./Account";
import Onboarding from "./Onboarding";
import Curriculum from "./Curriculum";
import VerifiedDsa from "./VerifiedDsa";
import Workspace from "./Workspace";
import LearningIntelligence from "./LearningIntelligence";
import AiPractice from "./AiPractice";

function Roadmap() {
  return (
    <section id="roadmap" className="roadmap">
      <h2>Project roadmap</h2>
      <ol>
        {stages.map((name, i) => (
          <li key={name} aria-current={i === 10 ? "step" : undefined}>
            <span className="index">{String(i + 1).padStart(2, "0")}</span>
            <span>{name}</span>
            <small>
              {i < 10 ? "Verified" : i === 10 ? "Under review" : "Planned"}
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
          <a href="#account">Open your account</a>
          <a href="#dsa">Open verified DSA practice</a>
          <a href="#workspace">Open coding workspace</a>
          <a href="#insights">Open learning insights</a>
          <a href="#practice">Open AI practice</a>
          <a className="action" href="#fundamentals">
            Browse fundamentals
          </a>
          <a className="action" href="#onboarding">
            Start learning setup
          </a>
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
        <AdminAccess />
      </div>
    </>
  );
}
function readView() {
  const hash = window.location.hash;
  if (hash === "#admin") return "admin";
  if (hash === "#account") return "account";
  if (hash === "#onboarding") return "onboarding";
  if (hash === "#fundamentals" || hash.startsWith("#fundamentals?lesson=")) return "fundamentals";
  if (hash === "#dsa") return "dsa";
  if (hash === "#workspace") return "workspace";
  if (hash === "#insights") return "insights";
  if (hash === "#practice") return "practice";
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
          : view === "account"
            ? "Account"
            : view === "onboarding"
              ? "Learning setup"
              : view === "fundamentals"
                ? "Programming fundamentals"
                : view === "dsa"
                  ? "Verified DSA practice"
                  : view === "workspace"
                    ? "Coding workspace"
                    : view === "insights" ? "Learning insights"
                      : view === "practice" ? "AI practice mode" : "Page unavailable") + " · SmartPrep AI";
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
            <a
              href="#account"
              aria-current={view === "account" ? "page" : undefined}
            >
              Account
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
        ) : view === "account" ? (
          <Account />
        ) : view === "onboarding" ? (
          <Onboarding />
        ) : view === "fundamentals" ? (
          <Curriculum />
        ) : view === "dsa" ? (
          <VerifiedDsa />
        ) : view === "workspace" ? (
          <Workspace />
        ) : view === "insights" ? (
          <LearningIntelligence />
        ) : view === "practice" ? (
          <AiPractice />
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
