import { useEffect, useState, type FormEvent } from "react";
import { Panel } from "./components";
import { clearWorkspaceJournals } from "./workspaceJournal";

type Profile = {
  user: { email: string; role: string; display_name: string | null };
  csrf_token: string;
  personalized_analysis: boolean;
};

class AccountError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
  }
}

async function accountApi<T>(
  path: string,
  method = "GET",
  body?: object,
  csrf?: string,
): Promise<T> {
  const response = await fetch("/api/v1/auth" + path, {
    method,
    credentials: "same-origin",
    signal: AbortSignal.timeout(10000),
    headers: {
      ...(body ? { "Content-Type": "application/json" } : {}),
      ...(csrf ? { "X-CSRF-Token": csrf } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await response.json();
  if (!response.ok)
    throw new AccountError(
      data.error?.message ?? "Account request failed.",
      response.status,
    );
  return data;
}

export function AdminAccess() {
  const [message, setMessage] = useState("Checking account access…");
  useEffect(() => {
    let active = true;
    accountApi("/admin")
      .then(() => {
        if (active) setMessage("Signed in as an administrator.");
      })
      .catch((error) => {
        if (active)
          setMessage(
            error.status === 401
              ? "Sign in to check administrator access."
              : error.status === 403
                ? "Your account has student access."
                : "Account access is unavailable. Reload to try again.",
          );
      });
    return () => {
      active = false;
    };
  }, []);
  return (
    <Panel title="Administration access">
      <p role="status">{message}</p>
      <p>Content review and user management are planned for Stage 14.</p>
      <a href="#account">Open account settings</a>
      <br />
      <a href="#roadmap">View the project roadmap →</a>
    </Panel>
  );
}

export function Account() {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [mode, setMode] = useState<"login" | "register" | "recover">("login");
  const [pending, setPending] = useState(true);
  const [github, setGithub] = useState(false);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState(() =>
    new URLSearchParams(location.search).has("account")
      ? "GitHub sign-in could not finish. Try again or sign in with a password."
      : "",
  );

  async function refresh() {
    try {
      setProfile(await accountApi<Profile>("/profile"));
    } catch (failure) {
      setProfile(null);
      if (!(failure instanceof AccountError && failure.status === 401))
        throw failure;
    }
  }
  useEffect(() => {
    let active = true;
    accountApi<Profile>("/profile")
      .then((result) => {
        if (active) setProfile(result);
      })
      .catch((failure) => {
        if (active && failure.status !== 401)
          setError("Account service is unavailable. Reload to try again.");
      })
      .finally(() => {
        if (active) setPending(false);
      });
    accountApi<{ github: boolean }>("/providers")
      .then((result) => {
        if (active) setGithub(result.github);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  async function perform(action: () => Promise<void>) {
    setPending(true);
    setError("");
    setNotice("");
    try {
      await action();
    } catch (failure) {
      if (profile && failure instanceof AccountError && failure.status === 401)
        setProfile(null);
      setError(
        failure instanceof AccountError
          ? failure.message
          : "Account service is unavailable. Try again.",
      );
    } finally {
      setPending(false);
    }
  }
  function signIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const fields = new FormData(form);
    void perform(async () => {
      const body = { password: fields.get("password") };
      await accountApi(
        "/" + mode,
        "POST",
        mode === "recover"
          ? { ...body, token: fields.get("token") }
          : { ...body, email: fields.get("email") },
      );
      form.reset();
      if (mode === "recover") {
        setMode("login");
        setNotice("Password updated. Sign in with your new password.");
      }
      await refresh();
    });
  }
  function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!profile) return;
    const fields = new FormData(event.currentTarget);
    void perform(async () => {
      await accountApi(
        "/profile",
        "PATCH",
        {
          display_name: fields.get("display_name"),
          personalized_analysis: fields.has("personalized_analysis"),
        },
        profile.csrf_token,
      );
      await refresh();
      setNotice("Profile saved.");
    });
  }
  function privateAction(path: string, message: string, confirm?: string) {
    if (!profile) return;
    void perform(async () => {
      await accountApi(
        path,
        confirm === undefined ? "POST" : "DELETE",
        confirm === undefined ? undefined : { confirm },
        profile.csrf_token,
      );
      clearWorkspaceJournals();
      await refresh();
      setNotice(message);
    });
  }

  return (
    <>
      <div className="intro">
        <h1>Account</h1>
      </div>
      {error && <p role="alert">{error}</p>}
      {notice && <p role="status">{notice}</p>}
      {!profile ? (
        <Panel
          title={
            mode === "register"
              ? "Create a student account"
              : mode === "recover"
                ? "Recover account"
                : "Sign in"
          }
        >
          <form className="account-form" onSubmit={signIn} key={mode}>
            {mode === "recover" ? (
              <label>
                Recovery code
                <input
                  name="token"
                  required
                  maxLength={43}
                  autoComplete="off"
                />
              </label>
            ) : (
              <label>
                Email
                <input
                  name="email"
                  type="email"
                  required
                  maxLength={254}
                  autoComplete="username"
                />
              </label>
            )}
            <label>
              {mode === "recover" ? "New password" : "Password"}
              <input
                name="password"
                type="password"
                required
                minLength={mode === "login" ? 1 : 12}
                maxLength={128}
                autoComplete={
                  mode === "login" ? "current-password" : "new-password"
                }
              />
            </label>
            {mode === "recover" && (
              <p>Enter the code issued by your local SmartPrep operator.</p>
            )}
            <button disabled={pending}>
              {mode === "register"
                ? "Create account"
                : mode === "recover"
                  ? "Reset password"
                  : "Sign in"}
            </button>
          </form>
          <div className="account-actions">
            {mode !== "login" && (
              <button onClick={() => setMode("login")} disabled={pending}>
                Back to sign in
              </button>
            )}
            {mode === "login" && (
              <>
                <button onClick={() => setMode("register")} disabled={pending}>
                  Create a student account
                </button>
                <button onClick={() => setMode("recover")} disabled={pending}>
                  Use a recovery code
                </button>
                {github && (
                  <a href="/api/v1/auth/github/start">Continue with GitHub</a>
                )}
              </>
            )}
          </div>
        </Panel>
      ) : (
        <div className="columns grid gap-5">
          <Panel title="Your profile">
            {profile.user.role === "student" && (
              <div className="account-actions">
                <a href="#onboarding">Continue to learning setup</a>
                <a href="#fundamentals">Open programming fundamentals</a>
                <a href="#dsa">Open verified DSA practice</a>
                <a href="#workspace">Open coding workspace</a>
              </div>
            )}
            <p>
              {profile.user.email} · {profile.user.role}
            </p>
            <form
              className="account-form"
              onSubmit={save}
              key={JSON.stringify(profile)}
            >
              <label>
                Display name
                <input
                  name="display_name"
                  defaultValue={profile.user.display_name ?? ""}
                  maxLength={80}
                />
              </label>
              <label className="checkbox">
                <input
                  type="checkbox"
                  name="personalized_analysis"
                  defaultChecked={profile.personalized_analysis}
                />
                Allow learning personalization
              </label>
              <button disabled={pending}>Save profile</button>
            </form>
            <div className="account-actions">
              <button
                disabled={pending}
                onClick={() => privateAction("/logout", "Signed out.")}
              >
                Sign out
              </button>
              <button
                disabled={pending}
                onClick={() =>
                  privateAction("/logout-all", "All sessions signed out.")
                }
              >
                Sign out everywhere
              </button>
            </div>
          </Panel>
          <Panel title="Privacy">
            <a href="/api/v1/auth/export">Download account data</a>
            <div className="account-form">
              <p>
                Reset removes your learning setup, baseline result, course
                progress, external DSA practice, coding drafts, learning events
                and skill estimates. It also turns off personalization.
              </p>
              <button
                disabled={pending}
                onClick={() =>
                  privateAction("/reset-learning", "Learning data reset.")
                }
              >
                Reset learning data
              </button>
            </div>
            <form
              className="account-form"
              onSubmit={(event) => {
                event.preventDefault();
                privateAction(
                  "/profile",
                  "Account deleted.",
                  String(new FormData(event.currentTarget).get("confirm")),
                );
              }}
            >
              <label>
                Type DELETE to permanently remove this account
                <input name="confirm" required pattern="DELETE" />
              </label>
              <button disabled={pending}>Delete account</button>
            </form>
          </Panel>
        </div>
      )}
    </>
  );
}
