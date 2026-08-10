/**
 * StudentDetail.jsx — Next-Level Editorial Student Intelligence Profile
 * Features:
 *   - AI SHAP Explanation Panel ("Why is this student flagged?")
 *   - Interactive Risk Impact Drivers (+42% Attendance Drop, +28% Academic Decline)
 *   - Attendance Dynamics Chart & Fee Breakdown
 *   - Interactive Quick Intervention Logger
 */

import { useState } from "react";
import { useParams, Link } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from "recharts";

const attendanceTrend = [
  { month: "Jan", pct: 92 },
  { month: "Feb", pct: 88 },
  { month: "Mar", pct: 75 },
  { month: "Apr", pct: 70 },
  { month: "May", pct: 65 },
  { month: "Jun", pct: 60 },
];

const marks = [
  { subject: "Mathematics", exam: "Midterm", score: 45, max: 100 },
  { subject: "Physics", exam: "Midterm", score: 52, max: 100 },
  { subject: "Chemistry", exam: "Quiz 2", score: 6, max: 20 },
];

const shapDrivers = [
  { feature: "Attendance Drop", detail: "Attended 60% of classes in last 30 days (-32% change)", impact: "+42% Risk Impact", color: "bg-rose-500", border: "border-rose-200 bg-rose-50/50" },
  { feature: "Academic Decline", detail: "Scored 6/20 in Chemistry Quiz 2 (Below passing 40%)", impact: "+28% Risk Impact", color: "bg-rose-500", border: "border-rose-200 bg-rose-50/50" },
  { feature: "Fee Overdue", detail: "Tuition fee payment overdue > 45 days (₹25,000 pending)", impact: "+15% Risk Impact", color: "bg-amber-500", border: "border-amber-200 bg-amber-50/50" },
];

export default function StudentDetail() {
  const { id } = useParams();
  const [showLogModal, setShowLogModal] = useState(false);
  const [note, setNote] = useState("");
  const [interventionsList, setInterventionsList] = useState([
    { date: "2024-10-15", type: "Counseling Session", desc: "Discussed 3-week attendance drop and academic stress.", status: "Completed" },
    { date: "2024-11-02", type: "Parent Mentor Meeting", desc: "Coordinated financial aid support options.", status: "Planned" },
  ]);

  const handleAddIntervention = (e) => {
    e.preventDefault();
    if (!note) return;
    setInterventionsList([
      { date: new Date().toISOString().split("T")[0], type: "Mentor Intervention", desc: note, status: "Completed" },
      ...interventionsList,
    ]);
    setNote("");
    setShowLogModal(false);
  };

  return (
    <div className="space-y-8">
      {/* Top Breadcrumb & Action Bar */}
      <div className="flex items-center justify-between">
        <Link
          to="/dashboard"
          className="inline-flex items-center gap-2 px-4 py-2 rounded-full border border-stone-300 hover:border-stone-900 text-stone-700 text-xs font-bold uppercase tracking-wider transition-colors"
        >
          ← Back to Roster
        </Link>
        <button
          onClick={() => setShowLogModal(true)}
          className="px-5 py-2.5 rounded-full bg-emerald-500 hover:bg-emerald-600 text-white text-xs font-bold uppercase tracking-widest shadow-md shadow-emerald-500/20 transition-all cursor-pointer"
        >
          + Log Quick Intervention
        </button>
      </div>

      {/* Student Profile Banner */}
      <motion.div
        className="bg-white rounded-[32px] p-8 border border-stone-200 shadow-sm flex flex-col md:flex-row items-start md:items-center justify-between gap-6"
        initial={{ opacity: 0, y: 15 }}
        animate={{ opacity: 1, y: 0 }}
      >
        <div className="flex items-center gap-5">
          <div className="w-16 h-16 rounded-full bg-stone-900 text-white font-extrabold text-xl flex items-center justify-center">
            PP
          </div>
          <div>
            <span className="px-3 py-1 rounded-full bg-emerald-100 text-emerald-800 text-[10px] font-bold uppercase tracking-widest">
              Student ID #{id || "2"}
            </span>
            <h1 className="text-3xl font-extrabold text-stone-900 tracking-tight mt-1">
              Priya Patel
            </h1>
            <p className="text-xs text-stone-500 font-semibold tracking-wider uppercase mt-0.5">
              Enrollment: EN2024002 · Department: Mechanical · Semester 5
            </p>
          </div>
        </div>

        <div className="text-left md:text-right bg-[#FAF6F0] p-4 rounded-2xl border border-stone-200">
          <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold uppercase tracking-wider bg-rose-100 text-rose-800">
            ● High Risk Flag
          </span>
          <p className="text-xs font-bold text-stone-600 uppercase tracking-widest mt-2">
            Calculated Risk Score: <span className="font-mono text-rose-600 font-extrabold text-sm">0.82</span>
          </p>
        </div>
      </motion.div>

      {/* ═══════════════════════════════════════════════════
          NEXT-LEVEL AI SHAP EXPLANATION INSIGHT CARD
          (Explains WHY the AI flagged this student with key drivers)
          ═══════════════════════════════════════════════════ */}
      <motion.div
        className="bg-white rounded-[32px] p-8 border border-stone-200 shadow-sm"
        initial={{ opacity: 0, y: 15 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.05 }}
      >
        <div className="flex items-center justify-between mb-6">
          <div>
            <span className="px-3 py-1 rounded-full bg-emerald-100 text-emerald-800 text-[10px] font-bold uppercase tracking-widest">
              Explainable AI (SHAP Insights)
            </span>
            <h2 className="text-xl font-bold text-stone-900 mt-2">
              Primary Risk Factor Breakdown
            </h2>
          </div>
          <span className="text-xs font-bold text-stone-400 uppercase tracking-widest">
            3 Factors Contributing to Risk Score
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {shapDrivers.map((driver, i) => (
            <div key={i} className={`p-5 rounded-2xl border ${driver.border} flex flex-col justify-between`}>
              <div>
                <div className="flex items-center justify-between text-xs font-bold mb-2">
                  <span className="text-stone-900">{driver.feature}</span>
                  <span className="font-mono text-rose-600">{driver.impact}</span>
                </div>
                <p className="text-xs text-stone-600 leading-relaxed font-medium">
                  {driver.detail}
                </p>
              </div>
              <div className="mt-4 pt-3 border-t border-stone-200/60 flex items-center justify-between text-[10px] font-bold uppercase tracking-wider text-stone-500">
                <span>AI Driver Priority</span>
                <span className="text-rose-700">High Weight</span>
              </div>
            </div>
          ))}
        </div>
      </motion.div>

      {/* Grid: Charts & Details */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        {/* Attendance Area Chart */}
        <motion.div
          className="bg-white rounded-[32px] p-8 border border-stone-200 shadow-sm"
          initial={{ opacity: 0, y: 15 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
        >
          <div className="flex items-center justify-between mb-6">
            <div>
              <span className="text-[10px] font-bold uppercase tracking-widest text-emerald-700">
                Attendance Dynamics
              </span>
              <h3 className="text-lg font-bold text-stone-900">Attendance Percentage Trend</h3>
            </div>
            <span className="text-xs font-mono font-bold text-rose-600 bg-rose-50 px-3 py-1 rounded-full border border-rose-200">
              60% Current
            </span>
          </div>

          <ResponsiveContainer width="100%" height={220}>
            <AreaChart data={attendanceTrend}>
              <defs>
                <linearGradient id="attGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#10b981" stopOpacity={0.25} />
                  <stop offset="100%" stopColor="#10b981" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#e7e5e4" />
              <XAxis dataKey="month" stroke="#78716c" fontSize={11} tickLine={false} />
              <YAxis domain={[0, 100]} stroke="#78716c" fontSize={11} tickLine={false} width={30} />
              <Tooltip contentStyle={{ backgroundColor: "#FAF6F0", borderRadius: 12, border: "1px solid #d6d3d1", fontSize: 12 }} />
              <Area type="monotone" dataKey="pct" stroke="#10b981" strokeWidth={3} fill="url(#attGrad)" dot={{ fill: "#10b981", r: 4 }} />
            </AreaChart>
          </ResponsiveContainer>
        </motion.div>

        {/* Academic Marks Card */}
        <motion.div
          className="bg-white rounded-[32px] p-8 border border-stone-200 shadow-sm"
          initial={{ opacity: 0, y: 15 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.15 }}
        >
          <span className="text-[10px] font-bold uppercase tracking-widest text-emerald-700">
            Academic Performance
          </span>
          <h3 className="text-lg font-bold text-stone-900 mb-6">Subject Marks Overview</h3>

          <div className="space-y-4">
            {marks.map((m, i) => {
              const pct = Math.round((m.score / m.max) * 100);
              const pass = pct >= 40;
              return (
                <div key={i} className="bg-[#FAF6F0] p-4 rounded-2xl border border-stone-200/80">
                  <div className="flex items-center justify-between text-xs font-bold text-stone-800 mb-2">
                    <span>{m.subject} ({m.exam})</span>
                    <span className="font-mono">{m.score} / {m.max} ({pct}%)</span>
                  </div>
                  <div className="h-2 bg-stone-200 rounded-full overflow-hidden">
                    <div
                      className={`h-full rounded-full ${pass ? "bg-emerald-500" : "bg-rose-500"}`}
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </motion.div>

        {/* Fee Payment Status */}
        <motion.div
          className="bg-white rounded-[32px] p-8 border border-stone-200 shadow-sm"
          initial={{ opacity: 0, y: 15 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2 }}
        >
          <span className="text-[10px] font-bold uppercase tracking-widest text-emerald-700">
            Financial Health
          </span>
          <h3 className="text-lg font-bold text-stone-900 mb-6">Fee Dues & Payment Status</h3>

          <div className="space-y-3">
            {[
              { name: "Tuition Fee (Semester 5)", due: 50000, paid: 25000, overdue: true },
              { name: "Hostel & Mess Fee", due: 30000, paid: 30000, overdue: false },
            ].map((f, i) => (
              <div key={i} className="p-4 rounded-2xl bg-[#FAF6F0] border border-stone-200 flex items-center justify-between">
                <div>
                  <p className="text-xs font-bold text-stone-900">{f.name}</p>
                  <p className="text-[10px] font-bold uppercase tracking-wider text-stone-400 mt-1">
                    {f.overdue ? "Overdue Warning" : "Fully Paid"}
                  </p>
                </div>
                <div className="text-right font-mono">
                  <p className={`text-sm font-extrabold ${f.overdue ? "text-rose-600" : "text-emerald-600"}`}>
                    ₹{(f.due - f.paid).toLocaleString()}
                  </p>
                  <p className="text-[10px] text-stone-400">Total: ₹{f.due.toLocaleString()}</p>
                </div>
              </div>
            ))}
          </div>
        </motion.div>

        {/* Intervention History */}
        <motion.div
          className="bg-white rounded-[32px] p-8 border border-stone-200 shadow-sm"
          initial={{ opacity: 0, y: 15 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.25 }}
        >
          <span className="text-[10px] font-bold uppercase tracking-widest text-emerald-700">
            Support History
          </span>
          <h3 className="text-lg font-bold text-stone-900 mb-6">Mentor Interventions Log</h3>

          <div className="space-y-4">
            {interventionsList.map((inv, i) => (
              <div key={i} className="p-4 rounded-2xl bg-[#FAF6F0] border border-stone-200 flex items-start justify-between">
                <div>
                  <span className="px-2.5 py-0.5 rounded-full bg-emerald-100 text-emerald-800 text-[9px] font-bold uppercase tracking-wider">
                    {inv.status}
                  </span>
                  <p className="text-xs font-bold text-stone-900 mt-2">{inv.type}</p>
                  <p className="text-xs text-stone-600 mt-1">{inv.desc}</p>
                </div>
                <span className="font-mono text-[10px] font-bold text-stone-400 uppercase">
                  {inv.date}
                </span>
              </div>
            ))}
          </div>
        </motion.div>
      </div>

      {/* Interactive Log Intervention Modal */}
      <AnimatePresence>
        {showLogModal && (
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-stone-900/60 backdrop-blur-xs">
            <motion.div
              className="bg-white rounded-[32px] p-8 max-w-md w-full border border-stone-200 shadow-2xl"
              initial={{ scale: 0.9, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0.9, opacity: 0 }}
            >
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-lg font-bold text-stone-900">Log Quick Intervention</h3>
                <button onClick={() => setShowLogModal(false)} className="text-stone-400 hover:text-stone-900 text-sm font-bold">✕</button>
              </div>
              <form onSubmit={handleAddIntervention} className="space-y-4">
                <div>
                  <label className="block text-xs font-bold uppercase tracking-wider text-stone-700 mb-2">Mentor Note for Priya Patel</label>
                  <textarea
                    value={note}
                    onChange={(e) => setNote(e.target.value)}
                    required
                    rows={3}
                    placeholder="Enter discussion notes or support action taken..."
                    className="w-full p-4 rounded-2xl bg-[#FAF6F0] border border-stone-200 text-xs font-medium outline-none focus:border-emerald-500 resize-none"
                  />
                </div>
                <div className="flex items-center justify-end gap-3 pt-2">
                  <button type="button" onClick={() => setShowLogModal(false)} className="px-5 py-2.5 rounded-full border border-stone-300 text-xs font-bold uppercase">Cancel</button>
                  <button type="submit" className="px-6 py-2.5 rounded-full bg-emerald-500 text-white text-xs font-bold uppercase tracking-wider shadow-md">Save Note</button>
                </div>
              </form>
            </motion.div>
          </div>
        )}
      </AnimatePresence>
    </div>
  );
}
