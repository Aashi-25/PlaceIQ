import { Navigate, Outlet, useLocation } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
export default function ProtectedRoute() {
  const { user, profile, loading, error, signOut } = useAuth();
  const { pathname } = useLocation();
  if (loading)
    return <div className="p-12 animate-pulse">Loading your session...</div>;
  if (!user) return <Navigate to="/login" replace />;
  if (error)
    return (
      <div className="p-12 space-y-4">
        <p role="alert">{error}</p>
        <button onClick={() => window.location.reload()}>Retry</button>
        <button className="ml-5" onClick={signOut}>
          Sign out
        </button>
      </div>
    );
  if (!profile)
    return <div className="p-12 animate-pulse">Loading permissions...</div>;
  if (pathname === "/admin" && profile.role !== "ADMIN")
    return <Navigate to="/dashboard" replace />;
  if (
    profile.role === "STUDENT" &&
    ["/dashboard", "/upload"].includes(pathname)
  )
    return profile.student_id ? (
      <Navigate to={`/students/${profile.student_id}`} replace />
    ) : (
      <div className="p-12">Your account needs a linked student profile.</div>
    );
  return <Outlet />;
}
