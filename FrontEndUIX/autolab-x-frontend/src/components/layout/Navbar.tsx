"use client";

import { useEffect, useState } from "react";
import { Search, Bell, ChevronDown, HelpCircle } from "lucide-react";

export default function Navbar() {
  const [currentTime, setCurrentTime] = useState("");

  // User Data (easy to connect with auth later)
  const researcher = {
    name: "Mr. Gurpreet Singh",
    role: "Lead Researcher",
  };

  // Notification Count (easy to connect with API later)
  const notificationCount = 12;

  // Professional live clock
  useEffect(() => {
    const updateTime = () => {
      const time = new Date().toLocaleTimeString("en-US", {
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",
        hour12: false,
      });
      setCurrentTime(time);
    };

    updateTime();
    const intervalId = setInterval(updateTime, 1000);

    return () => clearInterval(intervalId);
  }, []);

  return (
    <header className="sticky top-0 h-14 bg-[#0F1629] border-b border-[#1E2D47] flex items-center px-5 gap-3 flex-shrink-0 z-30">
      {/* Search Bar */}
      <div className="flex-1 max-w-[340px] flex items-center gap-3 bg-[#131B2E] border border-[#1E2D47] rounded-lg px-4 py-1.5">
        <Search size={14} className="text-[#4A5568] flex-shrink-0" />

        <input
          type="text"
          autoComplete="off"
          placeholder="Search anything..."
          aria-label="Search"
          className="bg-transparent border-none outline-none text-sm text-[#94A3B8] w-full placeholder:text-[#4A5568]"
        />

        <kbd className="text-[10px] text-[#4A5568] bg-[#1E2D47] border border-[#253550] rounded px-1.5 py-0.5">
          ⌘ K
        </kbd>
      </div>

      {/* Spacer */}
      <div className="flex-1" />

      {/* Live Clock */}
      <div className="font-mono text-sm text-[#94A3B8] bg-[#131B2E] border border-[#1E2D47] rounded-md px-3 py-1">
        {currentTime}
      </div>

      {/* System Health */}
      <div className="flex items-center gap-2 bg-emerald-950/50 border border-emerald-900/50 rounded-lg px-3 py-1">
        <div className="w-2 h-2 rounded-full bg-emerald-500" />
        <span className="text-xs font-semibold text-emerald-500">System Healthy</span>
        <ChevronDown size={12} className="text-emerald-500" />
      </div>

      {/* Notification Button */}
      <button
        type="button"
        aria-label="Notifications"
        className="relative w-9 h-9 flex items-center justify-center bg-[#131B2E] border border-[#1E2D47] rounded-lg hover:bg-[#1A2338] transition-colors"
      >
        <Bell size={16} className="text-[#94A3B8]" />
        {notificationCount > 0 && (
          <span className="absolute top-1.5 right-1.5 w-4 h-4 flex items-center justify-center bg-violet-600 text-[9px] font-bold rounded-full">
            {notificationCount}
          </span>
        )}
      </button>

      {/* Help Button */}
      <button
        type="button"
        aria-label="Help"
        className="w-9 h-9 flex items-center justify-center bg-[#131B2E] border border-[#1E2D47] rounded-lg hover:bg-[#1A2338] transition-colors"
      >
        <HelpCircle size={16} className="text-[#94A3B8]" />
      </button>

      {/* User Profile */}
      <button
        type="button"
        className="flex items-center gap-3 bg-[#131B2E] border border-[#1E2D47] rounded-lg pl-2 pr-4 py-1 hover:bg-[#1A2338] transition-colors"
      >
        <div className="w-7 h-7 rounded-full bg-gradient-to-br from-violet-600 to-pink-500 flex items-center justify-center text-xs font-bold text-white">
          AS
        </div>
        <div className="text-left">
          <div className="text-sm font-semibold text-slate-100">
            {researcher.name}
          </div>
          <div className="text-[10px] text-slate-400 -mt-0.5">
            {researcher.role}
          </div>
        </div>
        <ChevronDown size={14} className="text-slate-500" />
      </button>
    </header>
  );
}