/**
 * AdminPanel.jsx — Hope Rise Editorial System Administration Page
 */
import { motion } from "framer-motion";
import { useAuth } from "../context/AuthContext";

const users = [
  { id: "1", email: "admin@college.edu", role: "admin", active: true },
  { id: "2", email: "kumar@college.edu", role: "teacher", active: true },
  { id: "3", email: "sharma@college.edu", role: "teacher", active: true },
  { id: "4", email: "patel@college.edu", role: "teacher", active: false },
];

const metrics = [
  { label: "Accuracy", value: "94.2%", tag: "Random Forest" },
  { label: "Precision", value: "91.8%", tag: "High Risk Catch" },
  { label: "Recall", value: "89.5%", tag: "True Positive" },
  { label: "F1-Score", value: "90.6%", tag: "Balanced Model" },
];

export default function AdminPanel() {
  const { role } = useAuth();

  return (
    <div className="space-y-8">
      <div>
        <span className="px-4 py-1.5 rounded-full bg-emerald-100 text-emerald-800 text-[11px] font-bold uppercase tracking-widest">
          System Administration
        </span>
        <h1 className="text-3xl md:text-5xl font-extrabold text-stone-900 tracking-tight mt-3">
          Admin Control & Model Performance
        </h1>
        <p className="text-stone-500 font-semibold text-xs uppercase tracking-widest mt-2">
          Manage user permissions and evaluate ML risk scoring models.
        </p>
      </div>

      {/* User Roster Card */}
      <motion.div
        className="bg-white rounded-[32px] p-8 border border-stone-200 shadow-sm"
        initial={{ opacity: 0, y: 15 }}
        animate={{ opacity: 1, y: 0 }}
      >
        <div className="flex items-center justify-between mb-6">
          <div>
            <span className="text-[10px] font-bold uppercase tracking-widest text-emerald-700">
              User Roster
            </span>
            <h2 className="text-xl font-bold text-stone-900">Authorized Mentor Accounts</h2>
          </div>
          <button className="px-5 py-2 rounded-full bg-emerald-500 text-white text-xs font-bold uppercase tracking-widest shadow-md shadow-emerald-500/20 hover:bg-emerald-600 transition-colors">
            + Invite User
          </button>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-stone-200 text-[11px] font-bold uppercase tracking-wider text-stone-400">
                <th className="py-4 px-4">User Account</th>
                <th className="py-4 px-4">Assigned Role</th>
                <th className="py-4 px-4">Account Status</th>
                <th className="py-4 px-4 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-stone-100 text-sm">
              {users.map((u) => (
                <tr key={u.id} className="hover:bg-[#FAF6F0]/60 transition-colors">
                  <td className="py-4 px-4 font-bold text-stone-900">
                    <div className="flex items-center gap-3">
                      <div className="w-8 h-8 rounded-full bg-stone-900 text-white font-bold text-xs flex items-center justify-center">
                        {u.email[0].toUpperCase()}
                      </div>
                      <span>{u.email}</span>
                    </div>
                  </td>
                  <td className="py-4 px-4">
                    <span
                      className={`px-3 py-1 rounded-full text-xs font-bold uppercase tracking-wider ${
                        u.role === "admin"
                          ? "bg-purple-100 text-purple-800"
                          : "bg-emerald-100 text-emerald-800"
                      }`}
                    >
                      {u.role}
                    </span>
                  </td>
                  <td className="py-4 px-4">
                    <span className="inline-flex items-center gap-1.5 text-xs font-bold">
                      <span
                        className={`w-2 h-2 rounded-full ${
                          u.active ? "bg-emerald-500" : "bg-stone-300"
                        }`}
                      />
                      <span className={u.active ? "text-stone-800" : "text-stone-400"}>
                        {u.active ? "Active" : "Disabled"}
                      </span>
                    </span>
                  </td>
                  <td className="py-4 px-4 text-right">
                    <button className="w-8 h-8 rounded-full border border-stone-300 hover:border-stone-900 flex items-center justify-center text-stone-700 text-xs ml-auto transition-colors">
                      ✏️
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </motion.div>

      {/* Model Performance Cards (Big Numbers) */}
      <motion.div
        className="bg-white rounded-[32px] p-8 border border-stone-200 shadow-sm"
        initial={{ opacity: 0, y: 15 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.1 }}
      >
        <span className="text-[10px] font-bold uppercase tracking-widest text-emerald-700">
          Machine Learning Health
        </span>
        <h2 className="text-xl font-bold text-stone-900 mb-6">Model Validation Metrics</h2>

        <div className="grid grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
          {metrics.map((m) => (
            <div key={m.label} className="bg-[#FAF6F0] p-6 rounded-2xl border border-stone-200 text-center">
              <span className="text-[10px] font-bold uppercase tracking-wider text-stone-400">
                {m.label}
              </span>
              <p className="font-mono text-4xl font-extrabold text-emerald-600 my-2 tracking-tight">
                {m.value}
              </p>
              <span className="text-[10px] font-bold text-stone-500 uppercase tracking-widest">
                #{m.tag}
              </span>
            </div>
          ))}
        </div>

        <div className="bg-[#FAF6F0] rounded-2xl p-8 text-center border border-dashed border-stone-300">
          <p className="text-xs font-bold text-stone-600 uppercase tracking-widest">
            Confusion Matrix & Feature Importance Plots Available
          </p>
        </div>
      </motion.div>
    </div>
  );
}
