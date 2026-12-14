import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";

import { TOKEN_KEY } from "../api/client";
import { authApi } from "../api/endpoints";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem(TOKEN_KEY));
  const [user, setUser] = useState(null);
  // ``loading`` is true while we verify a stored token against /auth/me.
  const [loading, setLoading] = useState(Boolean(token));

  const applyToken = useCallback((value) => {
    if (value) {
      localStorage.setItem(TOKEN_KEY, value);
    } else {
      localStorage.removeItem(TOKEN_KEY);
    }
    setToken(value);
  }, []);

  // On first load (or page refresh) restore the session from the stored token.
  useEffect(() => {
    let active = true;
    if (!token) {
      setLoading(false);
      setUser(null);
      return () => {
        active = false;
      };
    }
    setLoading(true);
    authApi
      .me()
      .then((profile) => {
        if (active) setUser(profile);
      })
      .catch(() => {
        if (active) {
          applyToken(null);
          setUser(null);
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [token, applyToken]);

  const login = useCallback(
    async (email, password) => {
      const data = await authApi.login(email, password);
      applyToken(data.access_token);
      const profile = await authApi.me();
      setUser(profile);
      return profile;
    },
    [applyToken]
  );

  const register = useCallback((payload) => authApi.register(payload), []);

  const logout = useCallback(async () => {
    try {
      await authApi.logout();
    } catch {
      // Logout is best-effort; the token is discarded either way.
    }
    applyToken(null);
    setUser(null);
  }, [applyToken]);

  const value = useMemo(
    () => ({
      token,
      user,
      loading,
      isAuthenticated: Boolean(user),
      role: user?.role ?? null,
      login,
      register,
      logout,
    }),
    [token, user, loading, login, register, logout]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within an AuthProvider");
  return ctx;
}
