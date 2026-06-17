import { useState, useEffect } from "react";

export default function useAuth() {
  const [isAuthenticated, setIsAuthenticated] = useState(
    () => localStorage.getItem("isAuthenticated") === "true"
  );
  const [loginTime, setLoginTime] = useState(
    () => localStorage.getItem("loginTime") || null
  );

  const login = (email) => {
    localStorage.setItem("isAuthenticated", "true");
    localStorage.setItem("userName", email);
    const time = new Date().toISOString();
    localStorage.setItem("loginTime", time);
    setLoginTime(time);
    setIsAuthenticated(true);
  };

  const logout = () => {
    localStorage.removeItem("isAuthenticated");
    localStorage.removeItem("userName");
    localStorage.removeItem("loginTime");
    setLoginTime(null);
    setIsAuthenticated(false);
  };

  useEffect(() => {
    const storedLoginTime = localStorage.getItem("loginTime");
    if (storedLoginTime) {
      setLoginTime(storedLoginTime);
    }
  }, []);

  return { isAuthenticated, login, logout, loginTime };
}
