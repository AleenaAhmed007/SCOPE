import {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useState,
  type ReactNode,
} from "react";

const STORAGE_KEY = "scope.auth";
const LOGOUT_REDIRECT_KEY = "scope.logoutRedirect";

/** Hosted Cursor app: access is gated by Cursor sign-in, not an in-app password. */
export const CURSOR_APP = import.meta.env.VITE_CURSOR_APP === "true";

/** In-memory flag so StrictMode remounts do not lose the post-logout target. */
let pendingLogoutRedirect: string | null = null;

/**
 * Local academic demo accounts only. Omitted when building the Cursor-hosted app
 * so passwords are not shipped in that bundle.
 */
export const DEMO_USERS = CURSOR_APP
  ? ([] as ReadonlyArray<{ username: string; password: string; name: string }>)
  : ([
      { username: "admin", password: "scope2024", name: "SCOPE Admin" },
      { username: "analyst", password: "scope2024", name: "SCOPE Analyst" },
    ] as const);

type AuthUser = {
  username: string;
  name: string;
};

type AuthContextValue = {
  user: AuthUser | null;
  isAuthenticated: boolean;
  login: (username: string, password: string) => { ok: true } | { ok: false; error: string };
  logout: (redirectTo?: string) => void;
};

const AuthContext = createContext<AuthContextValue | null>(null);

const HOSTED_USER: AuthUser = { username: "viewer", name: "SCOPE Viewer" };

function readStoredUser(): AuthUser | null {
  if (CURSOR_APP) return HOSTED_USER;
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as AuthUser;
    if (!parsed?.username || !parsed?.name) return null;
    return parsed;
  } catch {
    return null;
  }
}

export function peekLogoutRedirect(): string | null {
  if (CURSOR_APP) return null;
  if (pendingLogoutRedirect) return pendingLogoutRedirect;
  try {
    return sessionStorage.getItem(LOGOUT_REDIRECT_KEY);
  } catch {
    return null;
  }
}

export function clearLogoutRedirect() {
  pendingLogoutRedirect = null;
  try {
    sessionStorage.removeItem(LOGOUT_REDIRECT_KEY);
  } catch {
    /* ignore */
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(() => readStoredUser());

  const login = useCallback((username: string, password: string) => {
    if (CURSOR_APP) {
      setUser(HOSTED_USER);
      return { ok: true as const };
    }
    const match = DEMO_USERS.find(
      (u) =>
        u.username.toLowerCase() === username.trim().toLowerCase() &&
        u.password === password,
    );
    if (!match) {
      return { ok: false as const, error: "Invalid username or password." };
    }
    clearLogoutRedirect();
    const next = { username: match.username, name: match.name };
    localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
    setUser(next);
    return { ok: true as const };
  }, []);

  const logout = useCallback((redirectTo = "/") => {
    if (CURSOR_APP) {
      // Cursor hosts the gate; in-app logout only returns to the public home.
      setUser(HOSTED_USER);
      return;
    }
    pendingLogoutRedirect = redirectTo;
    try {
      sessionStorage.setItem(LOGOUT_REDIRECT_KEY, redirectTo);
    } catch {
      /* ignore quota / private mode */
    }
    localStorage.removeItem(STORAGE_KEY);
    setUser(null);
  }, []);

  const value = useMemo(
    () => ({
      user,
      isAuthenticated: Boolean(user),
      login,
      logout,
    }),
    [user, login, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
