import { useState } from "react";
import { AuthError, confirmSignUp, forgotPassword, resendCode, resetPassword, signIn, signUp } from "../auth";

type Mode = "signin" | "signup" | "confirm" | "forgot" | "reset";

const TITLES: Record<Mode, string> = {
  signin: "Sign in",
  signup: "Create your account",
  confirm: "Check your email",
  forgot: "Reset your password",
  reset: "Choose a new password",
};

export function AuthPanel({ intro, onDone }: { intro?: string; onDone?: () => void }) {
  const [mode, setMode] = useState<Mode>("signin");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [code, setCode] = useState("");
  const [show, setShow] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [note, setNote] = useState("");

  const go = (m: Mode, message = "") => { setMode(m); setError(""); setNote(message); setCode(""); };

  async function run(fn: () => Promise<void>) {
    setError("");
    setBusy(true);
    try {
      await fn();
    } catch (e) {
      const err = e as AuthError;
      if (err.code === "UserNotConfirmedException") {
        await resendCode(email).catch(() => undefined);
        go("confirm", `Your email isn't confirmed yet. We sent a new code to ${email.trim()}.`);
      } else {
        setError(err.message || "Something went wrong. Try again.");
      }
    } finally {
      setBusy(false);
    }
  }

  const validEmail = /^\S+@\S+\.\S+$/.test(email.trim());
  const validPassword = password.length >= 8 && /\d/.test(password);

  function submit(e: React.FormEvent) {
    e.preventDefault();
    if (mode !== "confirm" && mode !== "reset" && !validEmail) { setError("Enter a valid email address."); return; }
    if ((mode === "signup" || mode === "reset") && !validPassword) { setError("Use at least 8 characters, including a number."); return; }
    if ((mode === "confirm" || mode === "reset") && !/^\d{6}$/.test(code.trim())) { setError("Enter the 6-digit code from the email."); return; }

    if (mode === "signin") run(async () => { await signIn(email, password); onDone?.(); });
    if (mode === "signup") run(async () => {
      await signUp(email, password);
      go("confirm", `We emailed a 6-digit code to ${email.trim()}. It can take a minute to arrive; check spam too.`);
    });
    if (mode === "confirm") run(async () => {
      await confirmSignUp(email, code);
      if (password) { await signIn(email, password); onDone?.(); }
      else go("signin", "Email confirmed. Sign in to continue.");
    });
    if (mode === "forgot") run(async () => {
      await forgotPassword(email);
      go("reset", `If ${email.trim()} has an account, we've emailed a 6-digit code to it.`);
    });
    if (mode === "reset") run(async () => {
      await resetPassword(email, code, password);
      await signIn(email, password);
      onDone?.();
    });
  }

  return (
    <div className="auth-card">
      <h2>{TITLES[mode]}</h2>
      {intro && mode === "signin" && <p className="muted">{intro}</p>}
      {note && <p className="auth-note" role="status">{note}</p>}

      <form onSubmit={submit} noValidate>
        {(mode === "signin" || mode === "signup" || mode === "forgot") && (
          <label className="field">
            <span>Email</span>
            <input type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} autoFocus />
          </label>
        )}
        {(mode === "confirm" || mode === "reset") && (
          <label className="field">
            <span>6-digit code</span>
            <input inputMode="numeric" autoComplete="one-time-code" maxLength={6} className="code-input"
              value={code} onChange={(e) => setCode(e.target.value.replace(/\D/g, ""))} autoFocus />
          </label>
        )}
        {(mode === "signin" || mode === "signup" || mode === "reset") && (
          <label className="field">
            <span>{mode === "reset" ? "New password" : "Password"}</span>
            <span className="pw">
              <input type={show ? "text" : "password"} value={password} onChange={(e) => setPassword(e.target.value)}
                autoComplete={mode === "signin" ? "current-password" : "new-password"} />
              <button type="button" className="pw-toggle" onClick={() => setShow(!show)}>{show ? "Hide" : "Show"}</button>
            </span>
            {mode !== "signin" && (
              <small className={password && !validPassword ? "text-bad" : "muted"}>At least 8 characters, including a number.</small>
            )}
          </label>
        )}

        {error && <p className="auth-error" role="alert">{error}</p>}

        <button className="btn btn-primary btn-block" disabled={busy}>
          {busy ? "Please wait…" : mode === "signin" ? "Sign in" : mode === "signup" ? "Create account"
            : mode === "confirm" ? "Confirm email" : mode === "forgot" ? "Send reset code" : "Set new password"}
        </button>
      </form>

      <div className="auth-links">
        {mode === "signin" && <>
          <span>New to Baithak? <button className="link" onClick={() => go("signup")}>Create an account</button></span>
          <button className="link" onClick={() => go("forgot")}>Forgot password?</button>
        </>}
        {mode === "signup" && <span>Already have an account? <button className="link" onClick={() => go("signin")}>Sign in</button></span>}
        {mode === "confirm" && <>
          <button className="link" disabled={busy} onClick={() => run(async () => { await resendCode(email); setNote(`New code sent to ${email.trim()}.`); })}>Send a new code</button>
          <button className="link" onClick={() => go("signin")}>Back to sign in</button>
        </>}
        {(mode === "forgot" || mode === "reset") && <button className="link" onClick={() => go("signin")}>Back to sign in</button>}
      </div>
    </div>
  );
}
