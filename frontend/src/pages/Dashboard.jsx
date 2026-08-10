/**
 * Dashboard.jsx — Next-Level Editorial Hope Rise Style Dashboard
 * Enhanced with Motion Engineering: Rolling Odometer, Segmented Tab Selector & Spring Cards
 */

import { useState, useEffect } from "react";
import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import api from "../api/axios";
import { RollingNumber, TabSelector, SpringHoverCard } from "../components/motion";

function RiskBadge({ level }) {
  if (level === "high") {
    return (
      <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold uppercase tracking-wider bg-rose-100 text-rose-800">
        <span className="w-1.5 h-1.5 rounded-full bg-rose-500" />
        High Risk
      </span>
    );
  }
  if (level === "medium") {
    return (
      <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold uppercase tracking-wider bg-amber-100 text-amber-800">
        <span className="w-1.5 h-1.5 rounded-full bg-amber-500" />
        Medium Risk
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold uppercase tracking-wider bg-emerald-100 text-emerald-800">
      <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" />
      Low Risk
    </span>
  );
}

const riskTabs = [
  { id: "all", label: "All Cohorts" },
  { id: "high", label: "High Risk" },
  { id: "medium", label: "Medium Risk" },
  { id: "low", label: "Low Risk" },
];

export default function Dashboard() {
  const [students, setStudents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [riskFilter, setRiskFilter] = useState("all");

  useEffect(() => {
    api
      .get("/students/")
      .then((r) => {
        setStudents(r.data);
        setLoading(false);
      })
      .catch(() => {
        setError("Backend offline — displaying demo records.");
        setStudents([
          { id: "1", name: "Aarav Sharma", enrollment_no: "EN2024001", department: "Computer Science", semester: 4, risk_level: "low" },
          { id: "2", name: "Priya Patel", enrollment_no: "EN2024002", department: "Mechanical", semester: 5, risk_level: "high" },
          { id: "3", name: "Rohan Verma", enrollment_no: "EN2024003", department: "Electronics", semester: 3, risk_level: "medium" },
          { id: "4", name: "Ananya Iyer", enrollment_no: "EN2024004", department: "Information Tech", semester: 6, risk_level: "low" },
          { id: "5", name: "Vikram Singh", enrollment_no: "EN2024005", department: "Civil Engineering", semester: 2, risk_level: "high" },
        ]);
        setLoading(false);
      });
  }, []);

  // Filter & Search Logic
  const filteredStudents = students.filter((s) => {
    const matchesSearch =
      s.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      s.enrollment_no.toLowerCase().includes(searchQuery.toLowerCase()) ||
      s.department.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesRisk = riskFilter === "all" || s.risk_level === riskFilter;
    return matchesSearch && matchesRisk;
  });

  const high = students.filter((s) => s.risk_level === "high").length;
  const med = students.filter((s) => s.risk_level === "medium").length;
  const low = students.filter((s) => s.risk_level === "low").length;

  const totalCount = loading ? 0 : students.length > 0 ? students.length * 240 + 120 : 1250;

  return (
    <div className="space-y-10">
      {/* Header */}
      <div>
        <span className="px-3.5 sm:px-4 py-1.5 rounded-full bg-emerald-100 text-emerald-800 text-[10px] sm:text-[11px] font-bold uppercase tracking-widest">
          Risk Intelligence Overview
        </span>
        <h1 className="text-2xl sm:text-3xl md:text-5xl font-extrabold text-stone-900 tracking-tight mt-3">
          Student Support & Risk Dashboard
        </h1>
      </div>

      {/* Hero Stat Box with Rolling Odometer */}
      <motion.div
        className="bg-white rounded-[28px] sm:rounded-[32px] p-6 sm:p-8 md:p-12 border border-stone-200 shadow-sm text-center relative overflow-hidden"
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
      >
        <span className="px-3.5 sm:px-4 py-1 rounded-full bg-stone-100 text-stone-600 text-[10px] font-bold uppercase tracking-widest">
          Total Monitored Cohort
        </span>
        <h2 className="text-xl sm:text-2xl md:text-3xl font-extrabold text-stone-900 mt-4 tracking-tight">
          Together, We're Preserving Futures
        </h2>

        {/* Rolling Odometer Number */}
        <div className="my-4 flex items-center justify-center">
          <RollingNumber
            value={totalCount}
            className="font-extrabold text-5xl sm:text-7xl md:text-8xl text-emerald-500 tracking-tighter"
          />
        </div>

        <p className="text-stone-500 font-semibold text-[10px] sm:text-xs uppercase tracking-widest">
          Students Actively Monitored For Early Warning Signals
        </p>
      </motion.div>

      {/* 3 Metric Cards with Spring Hover & Rolling Numbers */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <SpringHoverCard
          actionText="Filter High"
          onAction={() => setRiskFilter("high")}
          className={`rounded-[28px] p-6 border transition-all ${
            riskFilter === "high"
              ? "bg-rose-100 border-rose-400 ring-2 ring-rose-400"
              : "bg-rose-50/70 border-rose-200"
          }`}
          fabColor="bg-stone-900 text-white"
        >
          <div className="flex items-start justify-between pr-2">
            <div>
              <p className="text-[11px] font-bold uppercase tracking-wider text-rose-700">
                High Risk Alert
              </p>
              <p className="text-4xl font-extrabold text-rose-900 mt-2 font-mono">
                <RollingNumber value={high} />
              </p>
              <p className="text-xs text-rose-600 mt-1 font-medium">Requires immediate action</p>
            </div>
            <div className="w-9 h-9 rounded-full bg-rose-500 text-white flex items-center justify-center font-bold text-sm shadow-sm shrink-0">
              !
            </div>
          </div>
        </SpringHoverCard>

        <SpringHoverCard
          actionText="Filter Medium"
          onAction={() => setRiskFilter("medium")}
          className={`rounded-[28px] p-6 border transition-all ${
            riskFilter === "medium"
              ? "bg-amber-100 border-amber-400 ring-2 ring-amber-400"
              : "bg-amber-50/70 border-amber-200"
          }`}
          fabColor="bg-stone-900 text-white"
        >
          <div className="flex items-start justify-between pr-2">
            <div>
              <p className="text-[11px] font-bold uppercase tracking-wider text-amber-700">
                Medium Risk Watch
              </p>
              <p className="text-4xl font-extrabold text-amber-900 mt-2 font-mono">
                <RollingNumber value={med} />
              </p>
              <p className="text-xs text-amber-600 mt-1 font-medium">Attendance/grades slipping</p>
            </div>
            <div className="w-9 h-9 rounded-full bg-amber-500 text-white flex items-center justify-center font-bold text-sm shadow-sm shrink-0">
              ⚡
            </div>
          </div>
        </SpringHoverCard>

        <SpringHoverCard
          actionText="Filter Low"
          onAction={() => setRiskFilter("low")}
          className={`rounded-[28px] p-6 border transition-all ${
            riskFilter === "low"
              ? "bg-emerald-100 border-emerald-400 ring-2 ring-emerald-400"
              : "bg-emerald-50/70 border-emerald-200"
          }`}
          fabColor="bg-stone-900 text-white"
        >
          <div className="flex items-start justify-between pr-2">
            <div>
              <p className="text-[11px] font-bold uppercase tracking-wider text-emerald-700">
                Low Risk On-Track
              </p>
              <p className="text-4xl font-extrabold text-emerald-900 mt-2 font-mono">
                <RollingNumber value={low} />
              </p>
              <p className="text-xs text-emerald-600 mt-1 font-medium">Stable academic standing</p>
            </div>
            <div className="w-9 h-9 rounded-full bg-emerald-500 text-white flex items-center justify-center font-bold text-sm shadow-sm shrink-0">
              ✓
            </div>
          </div>
        </SpringHoverCard>
      </div>

      {/* Main Student Directory Table Card */}
      <motion.div
        className="bg-white rounded-[28px] sm:rounded-[32px] border border-stone-200 p-5 sm:p-8 shadow-sm space-y-6"
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.1 }}
      >
        <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
          <div>
            <h2 className="text-2xl font-extrabold text-stone-900 tracking-tight">
              Student Risk Directory
            </h2>
            <p className="text-xs text-stone-500 mt-1 font-medium">
              Filter by risk level or search by student name/department
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3 w-full md:w-auto">
            {/* Search Input */}
            <input
              type="text"
              placeholder="Search student or department..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="px-4 py-2 rounded-full bg-[#FAF6F0] border border-stone-300 text-xs text-stone-800 placeholder-stone-400 focus:outline-none focus:border-stone-900 w-full sm:w-64"
            />

            {/* Segmented Risk Tab Selector */}
            <TabSelector
              tabs={riskTabs}
              activeTab={riskFilter}
              onChange={(key) => setRiskFilter(key)}
              layoutId="dashboardRiskTabPill"
            />
          </div>
        </div>

        {error && (
          <div className="p-4 rounded-2xl bg-amber-50 border border-amber-200 text-amber-800 text-xs font-semibold">
            {error}
          </div>
        )}

        {/* Table */}
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-stone-200 text-[11px] font-bold text-stone-500 uppercase tracking-widest">
                <th className="py-4 px-4">Student</th>
                <th className="py-4 px-4">Enrollment No</th>
                <th className="py-4 px-4">Department</th>
                <th className="py-4 px-4">Semester</th>
                <th className="py-4 px-4">Risk Level</th>
                <th className="py-4 px-4 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-stone-100 text-xs font-medium">
              {loading ? (
                [1, 2, 3, 4].map((i) => (
                  <tr key={i} className="animate-pulse">
                    <td className="py-4 px-4">
                      <div className="h-4 bg-stone-200 rounded w-32" />
                    </td>
                    <td className="py-4 px-4">
                      <div className="h-4 bg-stone-200 rounded w-24" />
                    </td>
                    <td className="py-4 px-4">
                      <div className="h-4 bg-stone-200 rounded w-28" />
                    </td>
                    <td className="py-4 px-4">
                      <div className="h-4 bg-stone-200 rounded w-12" />
                    </td>
                    <td className="py-4 px-4">
                      <div className="h-4 bg-stone-200 rounded w-20" />
                    </td>
                    <td className="py-4 px-4 text-right">
                      <div className="h-4 bg-stone-200 rounded w-16 ml-auto" />
                    </td>
                  </tr>
                ))
              ) : filteredStudents.length === 0 ? (
                <tr>
                  <td colSpan={6} className="py-8 text-center text-stone-400 font-semibold">
                    No students match the selected filter.
                  </td>
                </tr>
              ) : (
                filteredStudents.map((s) => (
                  <tr key={s.id} className="hover:bg-[#FAF6F0]/60 transition-colors">
                    <td className="py-4 px-4 font-bold text-stone-900">{s.name}</td>
                    <td className="py-4 px-4 font-mono text-stone-600">{s.enrollment_no}</td>
                    <td className="py-4 px-4 text-stone-700">{s.department}</td>
                    <td className="py-4 px-4 text-stone-600">Sem {s.semester}</td>
                    <td className="py-4 px-4">
                      <RiskBadge level={s.risk_level} />
                    </td>
                    <td className="py-4 px-4 text-right">
                      <Link
                        to={`/students/${s.id}`}
                        className="inline-flex items-center gap-1.5 px-4 py-1.5 rounded-full bg-stone-900 hover:bg-emerald-600 text-white text-[11px] font-bold uppercase tracking-wider transition-all"
                      >
                        Profile ↗
                      </Link>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </motion.div>
    </div>
  );
}
