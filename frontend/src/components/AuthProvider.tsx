import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { currentSession, getAuthConfig, onSessionChange, signOut, type Session } from "../auth";

interface AuthState {
  ready: boolean;          // config loaded
  enabled: boolean;        // login switched on in the backend
  user: Session | null;
  signOut: () => void;
}

const Ctx = createContext<AuthState>({ ready: false, enabled: false, user: null, signOut });

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<Session | null>(currentSession());
  const [ready, setReady] = useState(false);
  const [enabled, setEnabled] = useState(false);

  useEffect(() => onSessionChange(setUser), []);
  useEffect(() => {
    getAuthConfig()
      .then((c) => setEnabled(!!c.clientId))
      .catch(() => setEnabled(true))     // offline: assume login is needed
      .finally(() => setReady(true));
  }, []);

  return <Ctx.Provider value={{ ready, enabled, user, signOut }}>{children}</Ctx.Provider>;
}

export const useAuth = () => useContext(Ctx);

/** True when the visitor may use organiser features right now. */
export function useSignedIn() {
  const { ready, enabled, user } = useAuth();
  return ready && (!enabled || !!user);
}
