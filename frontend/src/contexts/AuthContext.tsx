import { createContext, useContext, useEffect, useState } from "react";
import type { ReactNode } from "react";
import { apiService } from "../services/api";
import type { AuthStatus, FigmaToken } from "../services/api";

interface User {
  id: string;
  name?: string;
  email?: string;
}

interface AuthContextType {
  isAuthenticated: boolean;
  figmaToken: FigmaToken | null;
  user: User | null;
  loading: boolean;
  login: () => void;
  logout: () => Promise<void>;
  refreshAuthStatus: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
};

interface AuthProviderProps {
  children: ReactNode;
}

export const AuthProvider = ({ children }: AuthProviderProps) => {
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [figmaToken, setFigmaToken] = useState<FigmaToken | null>(null);
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const refreshAuthStatus = async () => {
    try {
      setLoading(true);
      const authStatus: AuthStatus = await apiService.checkAuthStatus();

      setIsAuthenticated(authStatus.isAuthenticated);
      setFigmaToken(authStatus.figmaToken || null);
      setUser(authStatus.user || null);
    } catch (error) {
      console.error("Failed to refresh auth status:", error);
      setIsAuthenticated(false);
      setFigmaToken(null);
      setUser(null);
    } finally {
      setLoading(false);
    }
  };

  const login = () => {
    window.location.href = apiService.getLoginUrl();
  };

  const logout = async () => {
    try {
      await apiService.logout();
      setIsAuthenticated(false);
      setFigmaToken(null);
      setUser(null);
    } catch (error) {
      console.error("Logout failed:", error);
    }
  };

  useEffect(() => {
    refreshAuthStatus();
  }, []);

  // Listen for auth callback (when user returns from Figma OAuth)
  useEffect(() => {
    const handleAuthCallback = () => {
      // If we're on the callback route, refresh auth status
      if (window.location.pathname === "/dashboard") {
        refreshAuthStatus();
      }
    };

    handleAuthCallback();
  }, []);

  const value: AuthContextType = {
    isAuthenticated,
    figmaToken,
    user,
    loading,
    login,
    logout,
    refreshAuthStatus,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};
