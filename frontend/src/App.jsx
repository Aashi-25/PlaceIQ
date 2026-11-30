/**
 * App.jsx — React Router v6 route definitions & Lenis smooth scrolling
 */
import { useEffect } from "react";
import { Routes, Route, Navigate } from "react-router-dom";
import Lenis from "lenis";
import ProtectedRoute from "./routes/ProtectedRoute";
import Layout from "./components/Layout";
import { ToastProvider } from "./components/ui";
import Home from "./pages/Home";
import Login from "./pages/Login";
import Dashboard from "./pages/Dashboard";
import StudentDetail from "./pages/StudentDetail";
import UploadData from "./pages/UploadData";
import Interventions from "./pages/Interventions";
import AdminPanel from "./pages/AdminPanel";
import Companies from "./pages/Companies";
import StudentDashboard from "./pages/StudentDashboard";
import StudentEligibility from "./pages/StudentEligibility";
import StudentCompanies from "./pages/StudentCompanies";
import StudentProfile from "./pages/StudentProfile";
import StudentActions from "./pages/StudentActions";

export default function App() {
  // Initialize Lenis smooth momentum scrolling
  useEffect(() => {
    const lenis = new Lenis({
      duration: 1.2,
      easing: (t) => Math.min(1, 1.001 - Math.pow(2, -10 * t)),
      smoothWheel: true,
      smoothTouch: false,
    });

    let frame;
    function raf(time) {
      lenis.raf(time);
      frame = requestAnimationFrame(raf);
    }
    frame = requestAnimationFrame(raf);

    return () => { cancelAnimationFrame(frame); lenis.destroy(); };
  }, []);

  return (
    <ToastProvider>
      <Routes>
      {/* Public routes */}
      <Route path="/" element={<Home />} />
      <Route path="/login" element={<Login />} />

      {/* Authenticated routes with role checks */}
      <Route element={<ProtectedRoute />}>
        <Route element={<Layout />}>
          {/* Student routes */}
          <Route path="/student" element={<Navigate to="/student/dashboard" replace />} />
          <Route path="/student/dashboard" element={<StudentDashboard />} />
          <Route path="/student/eligibility" element={<StudentEligibility />} />
          <Route path="/student/companies" element={<StudentCompanies />} />
          <Route path="/student/profile" element={<StudentProfile />} />
          <Route path="/student/actions" element={<StudentActions />} />

          {/* Staff / Coordinator routes */}
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/students/:id" element={<StudentDetail />} />
          <Route path="/upload" element={<UploadData />} />
          <Route path="/interventions" element={<Interventions />} />
          <Route path="/companies" element={<Companies />} />
          <Route path="/admin" element={<AdminPanel />} />
        </Route>
      </Route>

      {/* Catch-all fallback */}
      <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </ToastProvider>
  );
}
