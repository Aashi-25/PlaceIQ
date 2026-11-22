import { useState } from "react";
import { Outlet } from "react-router-dom";
import Navbar from "./Navbar";
import Sidebar from "./Sidebar";
import PlacementCopilot from "./PlacementCopilot";

export default function Layout() {
  const [sidebarOpen, setSidebarOpen] = useState(() => {
    if (typeof window !== "undefined") {
      const saved = localStorage.getItem("placeiq_sidebar_open");
      if (saved !== null) {
        return saved === "true";
      }
      return window.innerWidth >= 1024;
    }
    return true;
  });

  const toggleSidebar = () => {
    setSidebarOpen((prev) => {
      const next = !prev;
      localStorage.setItem("placeiq_sidebar_open", String(next));
      return next;
    });
  };

  const closeSidebar = () => {
    setSidebarOpen(false);
    localStorage.setItem("placeiq_sidebar_open", "false");
  };

  return (
    <div className="flex min-h-screen bg-[#FAF6F0] text-stone-900 font-sans selection:bg-emerald-500/20 selection:text-emerald-900">
      <Sidebar isOpen={sidebarOpen} onClose={closeSidebar} />
      <div className="flex-1 flex flex-col min-w-0 transition-all duration-200">
        <Navbar onToggleSidebar={toggleSidebar} isSidebarOpen={sidebarOpen} />
        <main className="flex-1 p-4 sm:p-6 md:p-10 overflow-auto">
          <Outlet />
        </main>
      </div>
      <PlacementCopilot />
    </div>
  );
}
