/**
 * ProtectedRoute.jsx — Bypassed for development so user can view all pages without login
 */
import { Outlet } from "react-router-dom";

export default function ProtectedRoute() {
  // Always render child routes (login bypassed)
  return <Outlet />;
}
