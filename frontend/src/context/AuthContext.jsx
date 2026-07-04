import { createContext, useContext, useState, useEffect } from 'react';
import { apiClient } from '../api/client';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    // Check if user has token and validate on load
    const token = localStorage.getItem("verifasal_token");
    if (token) {
      apiClient("/auth/me")
        .then(({ data }) => {
          setUser({ ...data, token });
        })
        .catch(() => {
          localStorage.removeItem("verifasal_token");
          setUser(null);
        })
        .finally(() => setIsLoading(false));
    } else {
      setIsLoading(false);
    }
  }, []);

  const login = async (username, password) => {
    try {
      const { data } = await apiClient("/auth/login", {
        body: { username, password }
      });
      localStorage.setItem("verifasal_token", data.token);
      setUser(data);
      return { success: true };
    } catch (error) {
      return { success: false, error: error };
    }
  };

  const logout = () => {
    localStorage.removeItem("verifasal_token");
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, login, logout, isLoading }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
