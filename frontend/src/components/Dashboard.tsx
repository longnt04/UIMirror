import { useState, useEffect } from "react";
import CodeEditor from "./CodeEditor";
import { apiService } from "../services/api";

interface FigmaToken {
  access_token: string;
  user_id: string;
  refresh_token?: string;
}

const Dashboard = () => {
  const [figmaToken, setFigmaToken] = useState<FigmaToken | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  useEffect(() => {
    checkAuth();
  }, []);

  const checkAuth = async () => {
    try {
      const data = await apiService.checkAuthStatus();
      if (data.isAuthenticated && data.figmaToken) {
        setFigmaToken(data.figmaToken);
      }
    } catch (err) {
      console.error("Auth check failed:", err);
    } finally {
      setIsLoading(false);
    }
  };

  const handleLogin = () => {
    window.location.href = apiService.getLoginUrl();
  };

  const handleLogout = async () => {
    try {
      await apiService.logout();
      setFigmaToken(null);
    } catch (err) {
      console.error("Logout failed:", err);
    }
  };

  return (
    <div className="min-h-screen bg-gray-100">
      <header className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 py-4 sm:px-6 lg:px-8 flex justify-between items-center">
          <h1 className="text-xl font-semibold text-gray-900">Dashboard</h1>
          {figmaToken ? (
            <button
              onClick={handleLogout}
              className="bg-red-500 hover:bg-red-600 text-white px-4 py-2 rounded-md text-sm font-medium"
            >
              Logout
            </button>
          ) : (
            <button
              onClick={handleLogin}
              className="bg-blue-500 hover:bg-blue-600 text-white px-4 py-2 rounded-md text-sm font-medium"
            >
              Login with Figma
            </button>
          )}
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {isLoading ? (
          <div className="text-center">Loading...</div>
        ) : !figmaToken ? (
          <div className="text-center py-12">
            <h2 className="text-2xl font-semibold text-gray-900 mb-4">
              Welcome to the Dashboard
            </h2>
            <p className="text-gray-600 mb-8">
              Please login with your Figma account to continue.
            </p>
            <button
              onClick={handleLogin}
              className="bg-blue-500 hover:bg-blue-600 text-white px-6 py-3 rounded-md text-lg font-medium"
            >
              Login with Figma
            </button>
          </div>
        ) : (
          <CodeEditor figmaToken={figmaToken} />
        )}
      </main>
    </div>
  );
};

export default Dashboard;
