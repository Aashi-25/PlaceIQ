/**
 * Navbar.jsx — Hope Rise Warm Editorial Responsive Navbar
 */
import { useAuth } from "../context/AuthContext";
import { Link } from "react-router-dom";

export default function Navbar({ onToggleSidebar, isSidebarOpen }) {
  const { user, role, signOut } = useAuth();

  return (
    <header className="h-16 bg-[#FAF6F0]/90 backdrop-blur-md border-b border-stone-200/80 px-3 sm:px-6 md:px-8 flex items-center justify-between sticky top-0 z-20">
      <div className="flex items-center gap-2.5 sm:gap-4">
        {/* Universal Sidebar Hamburger Toggle Button */}
        <button
          onClick={onToggleSidebar}
          className="p-2 sm:p-2.5 rounded-full border border-stone-300 text-stone-700 hover:bg-stone-200/70 hover:text-stone-900 transition-all flex items-center justify-center shrink-0 shadow-2xs active:scale-95"
          title={isSidebarOpen ? "Collapse sidebar" : "Expand sidebar"}
          aria-label="Toggle navigation"
          aria-expanded={isSidebarOpen}
        >
          <svg className="w-4 h-4 sm:w-5 sm:h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
          </svg>
        </button>

        {/* Compact logo shown when sidebar is collapsed on desktop */}
        {!isSidebarOpen && (
          <Link to="/" className="hidden md:flex items-center gap-2 mr-2 group">
            <div className="w-6 h-6 bg-stone-900 text-white rounded-full flex items-center justify-center text-[10px] font-bold group-hover:bg-emerald-600 transition-colors">
              P
            </div>
            <span className="font-extrabold text-xs text-stone-900 uppercase tracking-widest">
              PlaceIQ
            </span>
          </Link>
        )}

        <span className="hidden md:inline text-xs font-bold uppercase tracking-widest text-stone-500">
          Decision Support System
        </span>
        <span className="hidden sm:inline-block px-2.5 py-0.5 rounded-full bg-emerald-100 text-emerald-800 text-[10px] font-bold uppercase tracking-wider">
          Placement readiness
        </span>
      </div>

      <div className="flex items-center gap-2.5 sm:gap-6">
        {/* User Pill */}
        <div className="flex items-center gap-2 sm:gap-3 bg-white px-2.5 sm:px-3.5 py-1.5 rounded-full border border-stone-200 shadow-xs">
          <div className="w-6 h-6 bg-stone-900 text-white rounded-full flex items-center justify-center text-[10px] font-bold shrink-0">
            {user?.email?.[0]?.toUpperCase() || "A"}
          </div>
          <div className="hidden sm:block">
            <p className="text-xs font-bold text-stone-900 leading-none">{user?.email}</p>
            <p className="text-[10px] text-stone-400 font-semibold uppercase tracking-wider mt-0.5">{role}</p>
          </div>
        </div>

        <Link
          to="/"
          className="text-[11px] sm:text-xs font-bold uppercase tracking-wider text-stone-600 hover:text-stone-900 transition-colors whitespace-nowrap"
        >
          <span className="hidden sm:inline">Landing Page ↗</span>
          <span className="sm:hidden">Landing ↗</span>
        </Link>

        <button
          onClick={signOut}
          className="w-8 h-8 rounded-full border border-stone-300 flex items-center justify-center text-stone-500 hover:bg-stone-200/50 hover:text-stone-900 transition-colors shrink-0"
          title="Sign out"
        >
          <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
          </svg>
        </button>
      </div>
    </header>
  );
}
