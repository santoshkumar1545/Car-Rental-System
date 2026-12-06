import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { TOKEN_STORAGE } from "../services/api";
import {
  fetchMyProfile,
  loginUser,
  loginWithGoogleToken,
  logoutUser,
  registerUser,
  updateMyProfile,
} from "../services/authService";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);

  const storeSession = useCallback((tokenData) => {
    localStorage.setItem(TOKEN_STORAGE.ACCESS, tokenData.access_token);
    localStorage.setItem(TOKEN_STORAGE.REFRESH, tokenData.refresh_token);
    setUser(tokenData.user);
  }, []);

  const clearSession = useCallback(() => {
    localStorage.removeItem(TOKEN_STORAGE.ACCESS);
    localStorage.removeItem(TOKEN_STORAGE.REFRESH);
    setUser(null);
    setProfile(null);
  }, []);

  const refreshProfile = useCallback(async () => {
    const token = localStorage.getItem(TOKEN_STORAGE.ACCESS);
    if (!token) {
      setLoading(false);
      return null;
    }
    try {
      const res = await fetchMyProfile();
      setUser(res.data.user);
      setProfile(res.data.profile);
      return res.data;
    } catch {
      clearSession();
      return null;
    } finally {
      setLoading(false);
    }
  }, [clearSession]);

  useEffect(() => {
    refreshProfile();
  }, [refreshProfile]);

  const register = async (payload) => {
    const res = await registerUser(payload);
    storeSession(res.data);
    await refreshProfile();
    return res.data;
  };

  const login = async (payload) => {
    const res = await loginUser(payload);
    storeSession(res.data);
    await refreshProfile();
    return res.data;
  };

  const loginWithGoogle = async (idToken) => {
    const res = await loginWithGoogleToken(idToken);
    storeSession(res.data);
    await refreshProfile();
    return res.data;
  };

  const saveProfile = async (payload) => {
    const res = await updateMyProfile(payload);
    setUser(res.data.user);
    setProfile(res.data.profile);
    return res.data;
  };

  const logout = async () => {
    await logoutUser();
    clearSession();
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        profile,
        loading,
        isAuthenticated: Boolean(user),
        register,
        login,
        loginWithGoogle,
        saveProfile,
        refreshProfile,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside an AuthProvider");
  }
  return ctx;
}
