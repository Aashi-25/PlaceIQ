import { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { motion } from "framer-motion";
import { useAuth } from "../context/AuthContext";
import { Badge, Button, Card } from "../components/ui";
import { inputClass } from "../components/Placement";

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
    <div className="min-h-screen bg-[#FAF6F0] text-stone-900 flex flex-col justify-between p-5 sm:p-8 md:p-12">
      {/* Top Bar */}
      <div className="max-w-7xl w-full mx-auto flex items-center justify-between">
        <Link to="/" className="flex items-center gap-2.5 group">
          <div className="w-8 h-8 rounded-xl bg-[#1B4332] text-[#FAF6F0] flex items-center justify-center text-xs font-bold group-hover:bg-[#143325] transition-colors">
            P
          </div>
          <span className="font-bold text-sm tracking-tight text-stone-900">
            PlaceIQ
          </span>
        </Link>
        <Link to="/dashboard">
          <Button variant="secondary" size="sm" rightIcon={<span>↗</span>}>
            Placement Dashboard
          </Button>
        </Link>
      </div>

      {/* Main Login Card */}
      <motion.div
        className="max-w-md w-full mx-auto my-10"
        initial={{ opacity: 0, y: 18 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4 }}
      >
        <Card className="p-6 sm:p-9">
          <div className="text-center mb-7">
            <Badge variant="verified" dot size="sm" className="mb-3">
              Bhagwan Parshuram Institute of Technology
            </Badge>
            <h1 className="text-2xl sm:text-3xl font-bold text-stone-900 tracking-tight">
              Sign In to BPIT PlaceIQ
            </h1>
            <p className="text-stone-500 text-xs mt-2 leading-relaxed">
              Use your college credentials or assigned demo account
            </p>
          </div>

          {error && (
            <div
              role="alert"
              className="mb-5 p-3.5 rounded-xl bg-rose-50 border border-rose-200 text-rose-800 text-xs font-semibold"
            >
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-[11px] font-semibold uppercase tracking-wider text-stone-600 mb-1.5">
                College Email / Account Email
              </label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                placeholder="e.g. name@placeiq.edu"
                className={inputClass}
              />
            </div>

            <div>
              <div className="flex items-center justify-between mb-1.5">
                <label className="text-[11px] font-semibold uppercase tracking-wider text-stone-600">
                  Password
                </label>
                <span className="text-[11px] text-stone-400">
                  Contact TnP Cell for access
                </span>
              </div>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                placeholder="••••••••"
                className={inputClass}
              />
            </div>

            <Button
              type="submit"
              variant="primary"
              size="lg"
              loading={loading}
              className="w-full mt-2"
              rightIcon={!loading ? <span>→</span> : null}
            >
              {loading ? "Verifying Session..." : "Enter Portal"}
            </Button>
          </form>

          <div className="mt-6 pt-5 border-t border-[#EFE7DA] text-center">
            <p className="text-[11px] font-medium text-stone-500">
              Auth Status:{" "}
              <span className="text-[#1B4332] font-semibold">
                Supabase Session &amp; RBAC Protected
              </span>
            </p>
          </div>
        </Card>
      </motion.div>

      {/* Footer */}
      <div className="text-center text-xs font-medium text-stone-500">
        BPIT PlaceIQ · Bhagwan Parshuram Institute of Technology Training &amp; Placement Cell
      </div>
    </div>
  );
}
