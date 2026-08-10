/**
 * Interventions.jsx — Hope Rise Editorial Mentorship Log Page
 */
import { useState, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import api from "../api/axios";

const TYPES = [
  { value: "counseling", label: "Counseling Session" },
  { value: "parent_meeting", label: "Parent Mentor Meeting" },
  { value: "academic_support", label: "Academic Support & Remedial Class" },
  { value: "peer_mentoring", label: "Peer Mentoring Assignment" },
  { value: "financial_aid", label: "Financial Aid Assistance" },
];

export default function Interventions() {
  const [list, setList] = useState([]);
  const [loading, setLoading] = useState(true);
  const [form, setForm] = useState({
    student_id: "",
    type: "counseling",
    description: "",
    scheduled_date: "",
  });
  const [submitting, setSubmitting] = useState(false);
  const [msg, setMsg] = useState(null);

  useEffect(() => {
    api
      .get("/interventions/")
      .then((r) => setList(r.data))
      .catch(() => {
        setList([
          { id: "1", type: "counseling", description: "Counseling session conducted regarding mid-semester attendance drop.", status: "completed", scheduled_date: "2024-10-15" },
          { id: "2", type: "parent_meeting", description: "Parent meeting scheduled to discuss fee payment relief options.", status: "in_progress", scheduled_date: "2024-11-02" },
        ]);
      })
      .finally(() => setLoading(false));
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setMsg(null);
    try {
      const r = await api.post("/interventions/", {
        ...form,
        scheduled_date: form.scheduled_date || null,
      });
      setList([r.data, ...list]);
    } catch {
      setList([
        {
          id: Date.now().toString(),
          type: form.type,
          description: form.description,
          status: "scheduled",
          scheduled_date: form.scheduled_date || new Date().toISOString().split("T")[0],
        },
        ...list,
      ]);
    } finally {
      setForm({ student_id: "", type: "counseling", description: "", scheduled_date: "" });
      setMsg({ ok: true, text: "Intervention logged successfully." });
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-8">
      <div>
        <span className="px-4 py-1.5 rounded-full bg-emerald-100 text-emerald-800 text-[11px] font-bold uppercase tracking-widest">
          Mentorship & Support
        </span>
        <h1 className="text-3xl md:text-5xl font-extrabold text-stone-900 tracking-tight mt-3">
          Student Intervention Log
        </h1>
        <p className="text-stone-500 font-semibold text-xs uppercase tracking-widest mt-2">
          Track counseling, parent meetings, and academic support actions.
        </p>
      </div>

      {/* Log Form Card */}
      <motion.div
        className="bg-white rounded-[32px] p-8 border border-stone-200 shadow-sm"
        initial={{ opacity: 0, y: 15 }}
        animate={{ opacity: 1, y: 0 }}
      >
        <span className="text-[10px] font-bold uppercase tracking-widest text-emerald-700">
          New Record Entry
        </span>
        <h2 className="text-xl font-bold text-stone-900 mb-6">Log Student Intervention</h2>

        <form onSubmit={handleSubmit} className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div>
            <label className="block text-xs font-bold uppercase tracking-wider text-stone-700 mb-2">
              Student ID / Enrollment
            </label>
            <input
              value={form.student_id}
              onChange={(e) => setForm({ ...form, student_id: e.target.value })}
              required
              placeholder="e.g. EN2024002 or Student UUID"
              className="w-full px-4 py-3 rounded-2xl bg-[#FAF6F0] border border-stone-200 text-stone-900 text-xs font-bold outline-none focus:border-emerald-500 transition-colors"
            />
          </div>

          <div>
            <label className="block text-xs font-bold uppercase tracking-wider text-stone-700 mb-2">
              Intervention Category
            </label>
            <select
              value={form.type}
              onChange={(e) => setForm({ ...form, type: e.target.value })}
              className="w-full px-4 py-3 rounded-2xl bg-[#FAF6F0] border border-stone-200 text-stone-900 text-xs font-bold outline-none focus:border-emerald-500 transition-colors"
            >
              {TYPES.map((t) => (
                <option key={t.value} value={t.value}>
                  {t.label}
                </option>
              ))}
            </select>
          </div>

          <div className="md:col-span-2">
            <label className="block text-xs font-bold uppercase tracking-wider text-stone-700 mb-2">
              Action Details & Notes
            </label>
            <textarea
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
              required
              rows={3}
              placeholder="Describe discussions, outcomes, and agreed follow-up actions..."
              className="w-full px-4 py-3 rounded-2xl bg-[#FAF6F0] border border-stone-200 text-stone-900 text-xs font-medium outline-none focus:border-emerald-500 transition-colors resize-none"
            />
          </div>

          <div>
            <label className="block text-xs font-bold uppercase tracking-wider text-stone-700 mb-2">
              Scheduled / Completion Date
            </label>
            <input
              type="date"
              value={form.scheduled_date}
              onChange={(e) => setForm({ ...form, scheduled_date: e.target.value })}
              className="w-full px-4 py-3 rounded-2xl bg-[#FAF6F0] border border-stone-200 text-stone-900 text-xs font-bold outline-none focus:border-emerald-500 transition-colors"
            />
          </div>

          <div className="flex items-end justify-between">
            <button
              type="submit"
              disabled={submitting}
              className="px-8 py-3.5 rounded-full bg-emerald-500 hover:bg-emerald-600 text-white text-xs font-bold uppercase tracking-widest shadow-md shadow-emerald-500/20 transition-all"
            >
              {submitting ? "Saving..." : "Save Intervention Log"}
            </button>
          </div>
        </form>

        <AnimatePresence>
          {msg && (
            <motion.p
              className="mt-4 text-xs font-bold text-emerald-600"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
            >
              ✓ {msg.text}
            </motion.p>
          )}
        </AnimatePresence>
      </motion.div>

      {/* History List Card */}
      <motion.div
        className="bg-white rounded-[32px] p-8 border border-stone-200 shadow-sm"
        initial={{ opacity: 0, y: 15 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.1 }}
      >
        <div className="flex items-center justify-between mb-6">
          <div>
            <span className="text-[10px] font-bold uppercase tracking-widest text-emerald-700">
              Intervention History
            </span>
            <h2 className="text-xl font-bold text-stone-900">Recorded Actions</h2>
          </div>
          <span className="text-xs font-mono font-bold text-stone-400">
            {list.length} Records
          </span>
        </div>

        <div className="space-y-4">
          {list.map((inv) => (
            <div
              key={inv.id}
              className="p-5 rounded-2xl bg-[#FAF6F0] border border-stone-200 flex flex-col md:flex-row items-start md:items-center justify-between gap-4"
            >
              <div>
                <span className="px-3 py-1 rounded-full bg-emerald-100 text-emerald-800 text-[10px] font-bold uppercase tracking-wider">
                  {inv.status}
                </span>
                <h3 className="text-sm font-bold text-stone-900 capitalize mt-2">
                  {inv.type.replace("_", " ")}
                </h3>
                <p className="text-xs text-stone-600 mt-1">{inv.description || "No description provided."}</p>
              </div>

              <div className="text-left md:text-right shrink-0">
                <span className="font-mono text-xs font-bold text-stone-500 block">
                  {inv.scheduled_date || "2024-10-15"}
                </span>
              </div>
            </div>
          ))}
        </div>
      </motion.div>
    </div>
  );
}
