"use client";

import { useEffect, useState, useCallback } from "react";
import { Moon, Sun } from "lucide-react";

export default function ThemeToggle() {
  const [darkMode, setDarkMode] = useState(false);
  const [mounted, setMounted] = useState(false);

  // Apply theme function
  const applyTheme = useCallback((isDark: boolean) => {
    const root = document.documentElement;
    if (isDark) {
      root.classList.add("dark");
      localStorage.setItem("autolab-theme", "dark");
    } else {
      root.classList.remove("dark");
      localStorage.setItem("autolab-theme", "light");
    }
  }, []);

  // Initialize theme on mount
  useEffect(() => {
    const savedTheme = localStorage.getItem("autolab-theme");
    const prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;

    const initialDark = savedTheme === "dark" || (!savedTheme && prefersDark);

    setDarkMode(initialDark);
    applyTheme(initialDark);
    setMounted(true);
  }, [applyTheme]);

  // Listen for OS theme changes
  useEffect(() => {
    const media = window.matchMedia("(prefers-color-scheme: dark)");

    const handleChange = (e: MediaQueryListEvent) => {
      if (!localStorage.getItem("autolab-theme")) {
        setDarkMode(e.matches);
        applyTheme(e.matches);
      }
    };

    media.addEventListener("change", handleChange);
    return () => media.removeEventListener("change", handleChange);
  }, [applyTheme]);

  const toggleTheme = () => {
    const newMode = !darkMode;
    setDarkMode(newMode);
    applyTheme(newMode);
  };

  // Show skeleton until mounted (prevent hydration flash)
  if (!mounted) {
    return <div className="w-9 h-9 rounded-xl border border-[#1E2D47] bg-[#131B2E]" />;
  }

  return (
    <button
      type="button"
      aria-label={`Switch to ${darkMode ? "light" : "dark"} mode`}
      aria-pressed={darkMode}
      title={darkMode ? "Switch to Light Mode" : "Switch to Dark Mode"}
      onClick={toggleTheme}
      className="group relative flex items-center justify-center overflow-hidden w-9 h-9 rounded-xl border border-[#1E2D47] bg-[#131B2E] hover:bg-[#1A2338] hover:border-[#334155] hover:shadow-lg hover:shadow-violet-500/10 transition-all duration-300 active:scale-95 focus-visible:ring-2 focus-visible:ring-violet-500 focus-visible:ring-offset-2 focus-visible:ring-offset-[#0F1629]"
    >
      {/* Sun */}
      <Sun
        size={17}
        className={`absolute text-yellow-400 transition-all duration-500 ${
          darkMode ? "opacity-0 rotate-90 scale-75" : "opacity-100 rotate-0 scale-100"
        }`}
      />

      {/* Moon */}
      <Moon
        size={17}
        className={`absolute text-slate-300 transition-all duration-500 ${
          darkMode ? "opacity-100 rotate-0 scale-100" : "opacity-0 -rotate-90 scale-75"
        }`}
      />

      {/* Hover Glow */}
      <div className="absolute inset-0 rounded-xl bg-gradient-to-br from-violet-500/10 to-transparent opacity-0 group-hover:opacity-100 transition-opacity" />
    </button>
  );
}