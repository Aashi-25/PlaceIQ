/**
 * Navbar.jsx — Hope Rise Warm Editorial Navbar
 */
import { useAuth } from "../context/AuthContext";
import { Link } from "react-router-dom";

export default function Navbar() {
  const { user, role, signOut } = useAuth();

  return (
    <header className="h-16 bg-[#FAF6F0]/90 backdrop-blur-md border-b border-stone-200/80 px-8 flex items-center justify-between sticky top-0 z-20">
      <div className="flex items-center gap-3">
        <span className="text-xs font-bold uppercase tracking-widest text-stone-500">
          Decision Support System
        </span>
        <span className="px-2.5 py-0.5 rounded-full bg-emerald-100 text-emerald-800 text-[10px] font-bold uppercase tracking-wider">
          Scaffold Mode
        </span>
      </div>

      <div className="flex items-center gap-6">
        {/* User Pill */}
        <div className="flex items-center gap-3 bg-white px-3.5 py-1.5 rounded-full border border-stone-200 shadow-xs">
          <div className="w-6 h-6 bg-stone-900 text-white rounded-full flex items-center justify-center text-[10px] font-bold">
            {user?.email?.[0]?.toUpperCase() || "A"}
          </div>
          <div>
            <p className="text-xs font-bold text-stone-900 leading-none">{user?.email}</p>
            <p className="text-[10px] text-stone-400 font-semibold uppercase tracking-wider mt-0.5">{role}</p>
          </div>
        </div>

        <Link
          to="/"
          className="text-xs font-bold uppercase tracking-wider text-stone-600 hover:text-stone-900 transition-colors"
        >
          Landing Page ↗
        </Link>

        <button
          onClick={signOut}
          className="w-8 h-8 rounded-full border border-stone-300 flex items-center justify-center text-stone-500 hover:bg-stone-200/50 hover:text-stone-900 transition-colors"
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
