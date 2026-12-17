/**
 * Organiser login with Amazon Cognito, called directly over HTTPS (no SDK).
 * The app client id comes from the API's public /config route, so nothing
 * has to be copied into the frontend after a redeploy.
 */
import { API_URL } from "./config";

export interface Session { email: string; idToken: string; refreshToken: string; expiresAt: number }
interface AuthConfig { region: string; clientId: string }

const KEY = "baithak.session";
let configPromise: Promise<AuthConfig> | null = null;
let refreshing: Promise<Session | null> | null = null;
let session: Session | null = load();
const listeners = new Set<(s: Session | null) => void>();

function load(): Session | null {
  try {
    const raw = localStorage.getItem(KEY);
    return raw ? (JSON.parse(raw) as Session) : null;
  } catch {
    return null;
  }
}

function save(s: Session | null) {
  session = s;
  try {
    if (s) localStorage.setItem(KEY, JSON.stringify(s));
    else localStorage.removeItem(KEY);
  } catch {
    /* private mode: keep the session in memory only */
  }
  listeners.forEach((fn) => fn(s));
}

export function onSessionChange(fn: (s: Session | null) => void) {
  listeners.add(fn);
  return () => { listeners.delete(fn); };
}

export const currentSession = () => session;

export function getAuthConfig(): Promise<AuthConfig> {
  if (!configPromise) {
    configPromise = fetch(`${API_URL}/config`)
      .then((r) => (r.ok ? r.json() : { region: "", user_pool_client_id: "" }))
      .then((c) => ({ region: c.region || "ap-southeast-2", clientId: c.user_pool_client_id || "" }))
      .catch(() => {
        configPromise = null;   // try again next time
        throw new AuthError("Network", "Can't reach the server. Check your internet connection.");
      });
  }
  return configPromise;
}

export class AuthError extends Error {
  code: string;
  constructor(code: string, message: string) {
    super(message);
    this.code = code;
  }
}

const MESSAGES: Record<string, string> = {
  UsernameExistsException: "An account with this email already exists. Sign in instead.",
  UserNotConfirmedException: "Confirm your email first. Enter the code we sent you.",
  NotAuthorizedException: "That email and password don't match.",
  UserNotFoundException: "That email and password don't match.",
  CodeMismatchException: "That code is wrong. Use the code from the latest Baithak email.",
  ExpiredCodeException: "That code has expired. Send a new one.",
  InvalidPasswordException: "Use at least 8 characters, including a number.",
  LimitExceededException: "Too many attempts. Wait a few minutes, then try again.",
  TooManyRequestsException: "Too many attempts. Wait a few minutes, then try again.",
  TooManyFailedAttemptsException: "Too many attempts. Wait a few minutes, then try again.",
  CodeDeliveryFailureException: "We couldn't send the email. Check the address and try again.",
};

async function cognito<T>(action: string, body: Record<string, unknown>): Promise<T> {
  const { region, clientId } = await getAuthConfig();
  let res: Response;
  try {
    res = await fetch(`https://cognito-idp.${region}.amazonaws.com/`, {
      method: "POST",
      headers: {
        "content-type": "application/x-amz-json-1.1",
        "x-amz-target": `AWSCognitoIdentityProviderService.${action}`,
      },
      body: JSON.stringify({ ClientId: clientId, ...body }),
    });
  } catch {
    throw new AuthError("Network", "Can't reach the sign-in service. Check your internet connection.");
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const code = String(data.__type ?? "").split("#").pop() || "Unknown";
    const fallback = code === "InvalidParameterException" && data.message
      ? String(data.message).replace(/^.*?:\s*/, "")
      : "Something went wrong. Try again.";
    throw new AuthError(code, MESSAGES[code] ?? fallback);
  }
  return data as T;
}

function emailFromToken(idToken: string): string {
  try {
    const part = idToken.split(".")[1].replace(/-/g, "+").replace(/_/g, "/");
    const json = decodeURIComponent(
      atob(part).split("").map((c) => "%" + c.charCodeAt(0).toString(16).padStart(2, "0")).join(""));
    return JSON.parse(json).email ?? "";
  } catch {
    return "";
  }
}

type AuthResult = { AuthenticationResult?: { IdToken: string; RefreshToken?: string; ExpiresIn: number } };

function store(result: AuthResult, fallbackEmail: string, keepRefresh?: string): Session {
  const r = result.AuthenticationResult;
  if (!r) throw new AuthError("Challenge", "This account needs an extra step that Baithak doesn't support.");
  const s: Session = {
    email: emailFromToken(r.IdToken) || fallbackEmail,
    idToken: r.IdToken,
    refreshToken: r.RefreshToken ?? keepRefresh ?? "",
    expiresAt: Date.now() + r.ExpiresIn * 1000,
  };
  save(s);
  return s;
}

const clean = (email: string) => email.trim().toLowerCase();

export async function signIn(email: string, password: string) {
  const r = await cognito<AuthResult>("InitiateAuth", {
    AuthFlow: "USER_PASSWORD_AUTH",
    AuthParameters: { USERNAME: clean(email), PASSWORD: password },
  });
  return store(r, clean(email));
}

export const signUp = (email: string, password: string) =>
  cognito("SignUp", { Username: clean(email), Password: password,
    UserAttributes: [{ Name: "email", Value: clean(email) }] });

export const confirmSignUp = (email: string, code: string) =>
  cognito("ConfirmSignUp", { Username: clean(email), ConfirmationCode: code.trim() });

export const resendCode = (email: string) =>
  cognito("ResendConfirmationCode", { Username: clean(email) });

export const forgotPassword = (email: string) =>
  cognito("ForgotPassword", { Username: clean(email) });

export const resetPassword = (email: string, code: string, password: string) =>
  cognito("ConfirmForgotPassword", { Username: clean(email), ConfirmationCode: code.trim(), Password: password });

export function signOut() {
  save(null);
}

async function refresh(): Promise<Session | null> {
  const s = session;
  if (!s?.refreshToken) return null;
  try {
    const r = await cognito<AuthResult>("InitiateAuth", {
      AuthFlow: "REFRESH_TOKEN_AUTH",
      AuthParameters: { REFRESH_TOKEN: s.refreshToken },
    });
    return store(r, s.email, s.refreshToken);
  } catch (e) {
    if (e instanceof AuthError && e.code === "Network") return s;   // offline: keep the session
    save(null);
    return null;
  }
}

/** A valid ID token, refreshed when it is about to expire; null when signed out. */
export async function getIdToken(force = false): Promise<string | null> {
  if (!session) return null;
  if (!force && session.expiresAt - 60_000 > Date.now()) return session.idToken;
  if (!refreshing) refreshing = refresh().finally(() => { refreshing = null; });
  const s = await refreshing;
  return s?.idToken ?? null;
}
