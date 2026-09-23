/**
 * App.jsx — React Router v6 route definitions & Lenis smooth scrolling
 */
import { useEffect } from "react";
import { Routes, Route } from "react-router-dom";
import Lenis from "lenis";
import ProtectedRoute from "./routes/ProtectedRoute";
import Layout from "./components/Layout";
import Home from "./pages/Home";
import Login from "./pages/Login";
import Dashboard from "./pages/Dashboard";
import StudentDetail from "./pages/StudentDetail";
import UploadData from "./pages/UploadData";
import Interventions from "./pages/Interventions";
import AdminPanel from "./pages/AdminPanel";
import Companies from "./pages/Companies";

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
    <Routes>
      {/* Public routes */}
      <Route path="/" element={<Home />} />
      <Route path="/login" element={<Login />} />

      {/* Authenticated routes with role checks */}
      <Route element={<ProtectedRoute />}>
        <Route element={<Layout />}>
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/students/:id" element={<StudentDetail />} />
          <Route path="/upload" element={<UploadData />} />
          <Route path="/interventions" element={<Interventions />} />
          <Route path="/companies" element={<Companies />} />
          <Route path="/admin" element={<AdminPanel />} />
        </Route>
      </Route>
    </Routes>
  );
}
