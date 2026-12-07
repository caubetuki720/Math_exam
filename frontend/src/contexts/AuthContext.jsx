
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
} from "react";

import api from "../services/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const logout = useCallback(() => {
    localStorage.removeItem("math-ai-token");
    localStorage.removeItem("math-ai-user");
    setUser(null);
  }, []);

  const fetchCurrentUser = useCallback(async () => {
    const response = await api.get("/auth/me");

    const currentUser = response.data.user;

    setUser(currentUser);
    localStorage.setItem(
      "math-ai-user",
      JSON.stringify(currentUser)
    );

    return currentUser;
  }, []);

  const login = useCallback(async (email, password) => {
    const formData = new URLSearchParams();

    formData.append("username", email);
    formData.append("password", password);

    const response = await api.post("/auth/login", formData, {
      headers: {
        "Content-Type": "application/x-www-form-urlencoded",
      },
    });

    const token = response.data.access_token;

    if (!token) {
      throw new Error("Máy chủ không trả về access token!");
    }

    localStorage.setItem("math-ai-token", token);

    try {
      const currentUser = await fetchCurrentUser();
      return currentUser;
    } catch (error) {
      logout();
      throw error;
    }
  }, [fetchCurrentUser, logout]);

  useEffect(() => {
    let active = true;

    const initializeAuth = async () => {
      const token = localStorage.getItem("math-ai-token");

      if (!token) {
        if (active) setLoading(false);
        return;
      }

      try {
        const response = await api.get("/auth/me");

        if (active) {
          const currentUser = response.data.user;
          setUser(currentUser);

          localStorage.setItem(
            "math-ai-user",
            JSON.stringify(currentUser)
          );
        }
      } catch {
        localStorage.removeItem("math-ai-token");
        localStorage.removeItem("math-ai-user");

        if (active) setUser(null);
      } finally {
        if (active) setLoading(false);
      }
    };

    initializeAuth();

    return () => {
      active = false;
    };
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        login,
        logout,
        fetchCurrentUser,
        isAuthenticated: Boolean(user),
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth() {
  const context = useContext(AuthContext);

  if (!context) {
    throw new Error("useAuth phải được sử dụng bên trong AuthProvider!");
  }

  return context;
}
