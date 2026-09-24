import { Navigate, Outlet, useLocation } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
export default function ProtectedRoute() {
  const { user, profile, loading, error, signOut } = useAuth();
  const { pathname } = useLocation();
  if (loading)
    return (
      <div className="min-h-screen bg-[#FAF6F0] flex items-center justify-center">
        <div className="text-sm font-bold text-stone-500 animate-pulse tracking-wide">
          Loading your session...
        </div>
      </div>
    );
  if (!user) return <Navigate to="/login" replace />;
  if (error)
    return (
      <div className="min-h-screen bg-[#FAF6F0] flex items-center justify-center p-6">
        <div className="max-w-md w-full bg-white rounded-3xl p-8 border border-stone-200 shadow-sm text-center">
          <div className="w-12 h-12 rounded-full bg-rose-100 text-rose-700 flex items-center justify-center mx-auto mb-4 text-xl">⚠️</div>
          <h2 className="text-xl font-extrabold text-stone-900 mb-2">Authentication Error</h2>
          <p className="text-stone-600 text-sm mb-6" role="alert">{error}</p>
          <div className="flex justify-center gap-3">
            <button
              onClick={() => window.location.reload()}
              className="px-5 py-2.5 rounded-full border border-stone-300 hover:border-stone-900 text-stone-800 text-xs font-bold uppercase tracking-wider transition-colors"
            >
              Retry
            </button>
            <button
              onClick={signOut}
              className="px-5 py-2.5 rounded-full bg-stone-900 text-white text-xs font-bold uppercase tracking-wider hover:bg-stone-800 transition-colors"
            >
              Sign out
            </button>
          </div>
        </div>
      </div>
    );
  if (!profile)
    return (
      <div className="min-h-screen bg-[#FAF6F0] flex items-center justify-center">
        <div className="text-sm font-bold text-stone-500 animate-pulse tracking-wide">
          Loading permissions...
        </div>
      </div>
    );

  const isStudentPath = pathname === "/student" || pathname.startsWith("/student/");

  if (isStudentPath && profile.role !== "STUDENT")
    return <Navigate to="/dashboard" replace />;
  if (profile.role === "STUDENT" && !isStudentPath)
    return <Navigate to="/student/dashboard" replace />;
  if (profile.role === "STUDENT" && !profile.student_id)
    return (
      <div className="min-h-screen bg-[#FAF6F0] flex items-center justify-center p-6">
        <div className="max-w-md w-full bg-white rounded-3xl p-8 border border-stone-200 shadow-sm text-center">
          <div className="w-12 h-12 rounded-full bg-amber-100 text-amber-700 flex items-center justify-center mx-auto mb-4 text-xl">⚠️</div>
          <h2 className="text-xl font-extrabold text-stone-900 mb-2">Student Profile Not Linked</h2>
          <p className="text-stone-600 text-sm mb-6">
            Your account does not have a linked student record yet. Please contact your Training & Placement Coordinator (TPC) to link your account.
          </p>
          <button
            onClick={signOut}
            className="px-6 py-2.5 rounded-full bg-stone-900 text-white text-xs font-bold uppercase tracking-wider hover:bg-stone-800 transition-colors"
          >
            Sign Out
          </button>
        </div>
      </div>
    );
  if (pathname === "/admin" && profile.role !== "ADMIN")
    return <Navigate to="/dashboard" replace />;
  return <Outlet />;
}
