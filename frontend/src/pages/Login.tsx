import { FormEvent, useState } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { ArrowRight, Eye, EyeOff, Lock, User } from "lucide-react";
import { DEMO_USERS, useAuth } from "../auth/AuthContext";
import { fadeUp, stagger } from "../components/ui";

export default function Login() {
  const { isAuthenticated, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const from =
    (location.state as { from?: string } | null)?.from &&
    (location.state as { from?: string }).from !== "/login"
      ? (location.state as { from: string }).from
      : "/dashboard";

  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  if (isAuthenticated) {
    return <Navigate to={from} replace />;
  }

  const onSubmit = (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    const result = login(username, password);
    setSubmitting(false);
    if (!result.ok) {
      setError(result.error);
      return;
    }
    navigate(from, { replace: true });
  };

  return (
    <div className="mx-auto grid min-h-[70vh] max-w-lg items-center py-8">
      <motion.div
        variants={stagger}
        initial="hidden"
        animate="show"
        className="panel overflow-hidden p-0"
      >
        <div className="relative border-b border-line bg-gradient-to-br from-cyan/15 via-transparent to-violet/20 px-6 py-8 sm:px-8">
          <div className="bg-grid absolute inset-0 opacity-30" />
          <motion.p variants={fadeUp} className="eyebrow relative">
            Secure access
          </motion.p>
          <motion.h1
            variants={fadeUp}
            className="relative mt-2 font-display text-3xl font-semibold tracking-tight"
          >
            Sign in to SCOPE
          </motion.h1>
          <motion.p variants={fadeUp} className="relative mt-2 text-sm text-muted">
            Analytics dashboards, investigations, and the evidence ledger require an account.
            The home page stays public.
          </motion.p>
        </div>

        <form onSubmit={onSubmit} className="space-y-5 px-6 py-8 sm:px-8">
          <motion.div variants={fadeUp}>
            <label htmlFor="username" className="mb-1.5 block text-sm text-muted">
              Username
            </label>
            <div className="relative">
              <User size={16} className="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 text-muted" />
              <input
                id="username"
                name="username"
                autoComplete="username"
                className="field pl-10"
                placeholder="admin"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                required
              />
            </div>
          </motion.div>

          <motion.div variants={fadeUp}>
            <label htmlFor="password" className="mb-1.5 block text-sm text-muted">
              Password
            </label>
            <div className="relative">
              <Lock size={16} className="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 text-muted" />
              <input
                id="password"
                name="password"
                type={showPassword ? "text" : "password"}
                autoComplete="current-password"
                className="field pl-10 pr-11"
                placeholder="••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
              <button
                type="button"
                className="absolute right-3 top-1/2 -translate-y-1/2 text-muted hover:text-fg"
                onClick={() => setShowPassword((v) => !v)}
                aria-label={showPassword ? "Hide password" : "Show password"}
              >
                {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
              </button>
            </div>
          </motion.div>

          {error && (
            <motion.p
              initial={{ opacity: 0, y: 4 }}
              animate={{ opacity: 1, y: 0 }}
              className="rounded-xl border border-risk/30 bg-risk/10 px-3 py-2 text-sm text-risk"
              role="alert"
            >
              {error}
            </motion.p>
          )}

          <motion.button
            variants={fadeUp}
            type="submit"
            disabled={submitting}
            className="btn-primary w-full"
          >
            Sign in <ArrowRight size={16} />
          </motion.button>

          {DEMO_USERS.length > 0 && (
            <motion.div
              variants={fadeUp}
              className="rounded-xl border border-dashed border-line bg-white/[0.02] px-4 py-3 text-xs text-muted"
            >
              <p className="font-mono uppercase tracking-wider text-cyan/80">Demo accounts</p>
              <ul className="mt-2 space-y-1">
                {DEMO_USERS.map((u) => (
                  <li key={u.username}>
                    <span className="text-fg">{u.username}</span>
                    <span className="text-muted"> (password from VITE_DEMO_PASSWORD)</span>
                  </li>
                ))}
              </ul>
            </motion.div>
          )}

          <motion.p variants={fadeUp} className="text-center text-sm text-muted">
            Just browsing?{" "}
            <Link to="/" className="text-cyan hover:underline">
              Return to home
            </Link>
          </motion.p>
        </form>
      </motion.div>
    </div>
  );
}
