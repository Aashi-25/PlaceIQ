import { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { motion } from "framer-motion";
import { useAuth } from "../context/AuthContext";

export default function Login() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);
  const { signIn } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    const { error: err } = await signIn(email, password);
    if (err) {
      setError(err.message);
      setLoading(false);
    } else {
      navigate("/dashboard", { replace: true });
    }
  };

  return (
    <div className="min-h-screen bg-[#FAF6F0] text-stone-900 flex flex-col justify-between p-4 sm:p-6 md:p-12">
      {/* Top Bar */}
      <div className="max-w-7xl w-full mx-auto flex items-center justify-between gap-3">
        <Link to="/" className="flex items-center gap-2.5 shrink-0">
          <div className="w-8 h-8 rounded-full bg-stone-900 text-white flex items-center justify-center text-xs font-bold">
            P
          </div>
          <span className="font-extrabold text-sm uppercase tracking-widest text-stone-900">
            PlaceIQ
          </span>
        </Link>
        <Link
          to="/dashboard"
          className="px-4 sm:px-5 py-2 sm:py-2.5 rounded-full border border-stone-300 bg-white/60 hover:bg-white hover:border-stone-900 text-stone-800 text-[11px] sm:text-xs font-bold uppercase tracking-widest flex items-center gap-2 active:scale-[0.98] transition-all"
        >
          <span className="hidden xs:inline sm:inline">Placement Dashboard</span>
          <span className="sm:hidden">Dashboard</span>
          <div className="w-5 h-5 rounded-full border border-stone-400 flex items-center justify-center text-[10px]">
            ↗
          </div>
        </Link>
      </div>

      {/* Main Login Card */}
      <motion.div
        className="max-w-md w-full mx-auto bg-white rounded-[32px] sm:rounded-[36px] p-6 sm:p-8 md:p-12 border border-stone-200 shadow-sm my-8 sm:my-12"
        initial={{ opacity: 0, y: 25 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
      >
        <div className="text-center mb-8">
          <span className="inline-block px-4 py-1.5 rounded-full bg-emerald-100 text-emerald-800 text-[10px] font-bold uppercase tracking-widest mb-3">
            Bhagwan Parshuram Institute of Technology (BPIT)
          </span>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-stone-900 tracking-tight">
            Sign In to BPIT PlaceIQ
          </h1>
          <p className="text-stone-500 font-semibold text-xs uppercase tracking-wider mt-2">
            Use your college email (@bpitindia.edu.in)
          </p>
        </div>

        {error && (
          <div
            role="alert"
            className="mb-6 p-4 rounded-2xl bg-rose-50 border border-rose-200 text-rose-700 text-xs font-bold"
          >
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-5 sm:space-y-6">
          <div>
            <label className="block text-xs font-bold uppercase tracking-wider text-stone-700 mb-2">
              College Email / Account Email
            </label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              placeholder="e.g. name@bpitindia.edu.in"
              className="w-full px-5 py-3.5 rounded-2xl bg-[#FAF6F0] border border-stone-200 text-stone-900 text-xs font-bold outline-none focus:border-emerald-500 focus:ring-2 focus:ring-emerald-500/15 transition-all"
            />
          </div>

          <div>
            <div className="flex flex-wrap items-center justify-between gap-1 mb-2">
              <label className="text-xs font-bold uppercase tracking-wider text-stone-700">
                Password
              </label>
              <span className="text-[10px] text-stone-500">
                Contact your TnP Cell for account help
              </span>
            </div>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              placeholder="••••••••"
              className="w-full px-5 py-3.5 rounded-2xl bg-[#FAF6F0] border border-stone-200 text-stone-900 text-xs font-bold outline-none focus:border-emerald-500 focus:ring-2 focus:ring-emerald-500/15 transition-all"
            />
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-4 rounded-full bg-emerald-500 hover:bg-emerald-600 text-white text-xs font-bold uppercase tracking-widest shadow-lg shadow-emerald-500/20 active:scale-[0.98] transition-all cursor-pointer disabled:opacity-60 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-600 focus-visible:ring-offset-2"
          >
            {loading ? "Verifying Session..." : "Enter Portal →"}
          </button>
        </form>

        <div className="mt-8 pt-6 border-t border-stone-100 text-center">
          <p className="text-[11px] font-bold uppercase tracking-wider text-stone-400">
            Auth Status:{" "}
            <span className="text-emerald-600 font-extrabold">
              Supabase authentication
            </span>
          </p>
        </div>
      </motion.div>

      {/* Footer */}
      <div className="text-center text-xs font-bold uppercase tracking-wider text-stone-500">
        BPIT PlaceIQ · Bhagwan Parshuram Institute of Technology Training &amp; Placement Cell
      </div>
    </div>
  );
}
