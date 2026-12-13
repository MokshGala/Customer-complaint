import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api, getToken, post, setToken } from "./api";

const AuthContext = createContext(null);

export const HOME_BY_ROLE = {
  client: "/client/tickets",
  coordinator: "/coordinator/inbox",
  technician: "/technician/visits",
  manager: "/manager",
};

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(Boolean(getToken()));

  useEffect(() => {
    if (!getToken()) return;
    api("/auth/me/")
      .then(setUser)
      .catch(() => setToken(null))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    const onLogout = () => setUser(null);
    window.addEventListener("sc:logout", onLogout);
    return () => window.removeEventListener("sc:logout", onLogout);
  }, []);

  const login = useCallback(async (email, password) => {
    const data = await post("/auth/login/", { email, password });
    setToken(data.token);
    setUser(data.user);
    return data.user;
  }, []);

  // Throws an Error whose `.fields` holds per-field messages from the server.
  const signup = useCallback(async (form) => {
    const data = await post("/auth/signup/", form);
    setToken(data.token);
    setUser(data.user);
    return data.user;
  }, []);

  const logout = useCallback(async () => {
    try { await post("/auth/logout/"); } catch { /* token may already be gone */ }
    setToken(null);
    setUser(null);
  }, []);

  return <AuthContext.Provider value={{ user, loading, login, signup, logout }}>{children}</AuthContext.Provider>;
}

export const useAuth = () => useContext(AuthContext);
