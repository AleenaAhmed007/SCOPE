import { useEffect, useRef, useState } from "react";
import { Link, NavLink, Navigate, Outlet, Route, Routes, useLocation } from "react-router-dom";
import { AnimatePresence, motion, useScroll, useSpring } from "framer-motion";
import {
  BookOpen,
  BrainCircuit,
  Briefcase,
  ChevronDown,
  FileSearch,
  Gauge,
  Home,
  LogIn,
  LogOut,
  Mail,
  Menu,
  Package,
  ShieldCheck,
  Sparkles,
  Truck,
  Users,
  X,
  type LucideIcon,
} from "lucide-react";
import { getHealth } from "./api";
import { CURSOR_APP, clearLogoutRedirect, useAuth } from "./auth/AuthContext";
import ProtectedRoute from "./components/ProtectedRoute";
import { usingSampleData } from "./sampleApi";
import Overview from "./pages/Overview";
import About from "./pages/About";
import HowItWorks from "./pages/HowItWorks";
import Business from "./pages/Business";
import Contact from "./pages/Contact";
import Dashboard from "./pages/Dashboard";
import Orders from "./pages/Orders";
import Vendors from "./pages/Vendors";
import Risk from "./pages/Risk";
import Documents from "./pages/Documents";
import Investigate from "./pages/Investigate";
import Evidence from "./pages/Evidence";
import Login from "./pages/Login";

const siteLinks = [
  { to: "/", label: "Home", icon: Home },
  { to: "/about", label: "About", icon: Users },
  { to: "/how-it-works", label: "How it works", icon: BookOpen },
  { to: "/business", label: "Business", icon: Briefcase },
  { to: "/contact", label: "Contact", icon: Mail },
] as const;

const analyticsLinks = [
  { to: "/dashboard", label: "Dashboard", icon: Gauge },
  { to: "/orders", label: "Orders", icon: Package },
  { to: "/vendors", label: "Vendors", icon: Truck },
  { to: "/risk", label: "Risk", icon: BrainCircuit },
  { to: "/documents", label: "Documents", icon: FileSearch },
  { to: "/investigate", label: "Investigate", icon: Sparkles },
  { to: "/evidence", label: "Evidence", icon: ShieldCheck },
] as const;

function Logo() {
  return (
    <NavLink to="/" className="group flex shrink-0 items-center gap-2.5">
      <span className="relative grid h-9 w-9 place-items-center rounded-xl bg-gradient-to-br from-cyan to-violet shadow-[0_0_24px_-6px_rgba(34,211,238,0.55)]">
        <span className="absolute inset-[3px] rounded-[9px] bg-void" />
        <motion.svg
          viewBox="0 0 24 24"
          className="relative h-5 w-5"
          animate={{ rotate: 360 }}
          transition={{ duration: 18, repeat: Infinity, ease: "linear" }}
        >
          <circle cx="12" cy="12" r="8" fill="none" stroke="#22D3EE" strokeWidth="1.6" strokeDasharray="3 3" />
          <circle cx="12" cy="12" r="3" fill="#A78BFA" />
        </motion.svg>
      </span>
      <span className="leading-none">
        <span className="block font-display text-lg font-bold tracking-tight transition-colors group-hover:text-cyan">
          SCOPE
        </span>
        <span className="hidden font-mono text-[10px] uppercase tracking-[0.16em] text-muted sm:block">
          Predictive Evidence
        </span>
      </span>
    </NavLink>
  );
}

function ApiStatus() {
  const [ok, setOk] = useState<boolean | null>(null);
  useEffect(() => {
    let alive = true;
    const check = () =>
      getHealth()
        .then(() => alive && setOk(true))
        .catch(() => alive && setOk(false));
    check();
    const t = setInterval(check, 20000);
    return () => {
      alive = false;
      clearInterval(t);
    };
  }, []);
  const color = ok == null ? "bg-muted" : ok ? "bg-ok" : "bg-risk";
  const label = usingSampleData ? "ML" : ok == null ? "API…" : ok ? "Live" : "Offline";
  return (
    <span
      className="hidden items-center gap-2 xl:inline-flex"
      title={
        usingSampleData
          ? "Hosted ML predictions from trained SCOPE models"
          : ok == null
            ? "Checking API"
            : ok
              ? "API online"
              : "API offline"
      }
    >
      <span className="relative flex h-2 w-2">
        {ok && <span className={`absolute inline-flex h-full w-full animate-ping rounded-full ${color} opacity-60`} />}
        <span className={`relative inline-flex h-2 w-2 rounded-full ${color}`} />
      </span>
      <span className="font-mono text-[11px] text-muted">{label}</span>
    </span>
  );
}

function AuthControls() {
  const { isAuthenticated, user, logout } = useAuth();

  if (CURSOR_APP) {
    return (
      <NavLink
        to="/dashboard"
        className="group relative inline-flex shrink-0 items-center gap-2 overflow-hidden rounded-full bg-gradient-to-r from-cyan to-violet px-4 py-2 text-[13px] font-semibold text-void shadow-glow transition hover:brightness-110"
      >
        <Gauge size={14} />
        Open app
      </NavLink>
    );
  }

  if (!isAuthenticated) {
    return (
      <NavLink
        to="/login"
        className="group relative inline-flex shrink-0 items-center gap-2 overflow-hidden rounded-full bg-gradient-to-r from-cyan to-violet px-4 py-2 text-[13px] font-semibold text-void shadow-glow transition hover:brightness-110"
      >
        <LogIn size={14} />
        Sign in
      </NavLink>
    );
  }

  const initial = (user?.username || user?.name || "S").charAt(0).toUpperCase();

  return (
    <div className="flex shrink-0 items-center gap-2">
      <span
        className="hidden items-center gap-2 rounded-full border border-line bg-white/[0.03] py-1 pl-1 pr-3 xl:inline-flex"
        title={user?.name}
      >
        <span className="grid h-7 w-7 place-items-center rounded-full bg-gradient-to-br from-cyan/30 to-violet/30 font-display text-[11px] font-bold text-cyan">
          {initial}
        </span>
        <span className="max-w-[7.5rem] truncate text-[12px] text-fg/90">{user?.name}</span>
      </span>
      <button
        type="button"
        className="inline-flex items-center gap-1.5 rounded-full border border-line bg-white/[0.03] px-3 py-2 text-[13px] text-muted transition hover:border-risk/40 hover:bg-risk/10 hover:text-risk"
        onClick={() => logout("/")}
      >
        <LogOut size={14} />
        <span className="hidden sm:inline">Sign out</span>
      </button>
    </div>
  );
}

function SiteLink({ to, label, end }: { to: string; label: string; end?: boolean }) {
  return (
    <NavLink
      to={to}
      end={end}
      className={({ isActive }) =>
        `relative px-3 py-2 text-[13px] font-medium tracking-wide transition-colors ${
          isActive ? "text-fg" : "text-muted hover:text-fg"
        }`
      }
    >
      {({ isActive }) => (
        <>
          {label}
          {isActive && (
            <motion.span
              layoutId="site-underline"
              className="absolute inset-x-3 -bottom-[1px] h-[2px] rounded-full bg-gradient-to-r from-cyan to-violet"
              transition={{ type: "spring", stiffness: 420, damping: 34 }}
            />
          )}
        </>
      )}
    </NavLink>
  );
}

function AnalyticsMenu() {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  const location = useLocation();
  const active = analyticsLinks.some((l) => location.pathname === l.to);

  useEffect(() => {
    setOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    if (!open) return;
    const onPointer = (e: MouseEvent) => {
      if (!ref.current?.contains(e.target as Node)) setOpen(false);
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(false);
    };
    window.addEventListener("mousedown", onPointer);
    window.addEventListener("keydown", onKey);
    return () => {
      window.removeEventListener("mousedown", onPointer);
      window.removeEventListener("keydown", onKey);
    };
  }, [open]);

  return (
    <div className="relative" ref={ref}>
      <button
        type="button"
        aria-expanded={open}
        aria-haspopup="menu"
        onClick={() => setOpen((v) => !v)}
        className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-[13px] font-medium transition ${
          active || open
            ? "border-cyan/35 bg-cyan/10 text-cyan"
            : "border-line bg-white/[0.03] text-muted hover:border-cyan/30 hover:text-fg"
        }`}
      >
        <Gauge size={14} />
        Analytics
        <ChevronDown size={14} className={`transition-transform ${open ? "rotate-180" : ""}`} />
      </button>
      <AnimatePresence>
        {open && (
          <motion.div
            role="menu"
            initial={{ opacity: 0, y: 8, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 6, scale: 0.98 }}
            transition={{ duration: 0.18 }}
            className="absolute right-0 top-[calc(100%+10px)] z-50 w-56 overflow-hidden rounded-2xl border border-line bg-deep/95 p-1.5 shadow-[0_20px_60px_-20px_rgba(0,0,0,0.75)] backdrop-blur-xl"
          >
            <div className="pointer-events-none absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-cyan/50 to-transparent" />
            {analyticsLinks.map(({ to, label, icon: Icon }) => (
              <NavLink
                key={to}
                to={to}
                role="menuitem"
                className={({ isActive }) =>
                  `flex items-center gap-2.5 rounded-xl px-3 py-2.5 text-[13px] transition ${
                    isActive
                      ? "bg-gradient-to-r from-cyan/20 to-violet/15 text-fg"
                      : "text-muted hover:bg-white/[0.04] hover:text-fg"
                  }`
                }
              >
                <Icon size={15} className="text-cyan" />
                {label}
              </NavLink>
            ))}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

function MobileLink({
  to,
  label,
  icon: Icon,
  end,
}: {
  to: string;
  label: string;
  icon: LucideIcon;
  end?: boolean;
}) {
  return (
    <NavLink
      to={to}
      end={end}
      className={({ isActive }) =>
        `flex items-center gap-3 rounded-2xl px-3.5 py-3 text-sm transition ${
          isActive
            ? "bg-gradient-to-r from-cyan/20 to-violet/10 text-fg ring-1 ring-cyan/25"
            : "text-fg/85 hover:bg-white/[0.04]"
        }`
      }
    >
      <span className="grid h-9 w-9 place-items-center rounded-xl bg-white/[0.04] text-cyan ring-1 ring-line">
        <Icon size={16} />
      </span>
      {label}
    </NavLink>
  );
}

function PageShell() {
  const location = useLocation();
  return (
    <motion.div
      key={location.pathname}
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3, ease: [0.22, 1, 0.36, 1] }}
    >
      <Outlet />
    </motion.div>
  );
}

export default function App() {
  const location = useLocation();
  const { isAuthenticated } = useAuth();
  const { scrollYProgress } = useScroll();
  const progress = useSpring(scrollYProgress, { stiffness: 120, damping: 24 });
  const [scrolled, setScrolled] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 8);
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => {
    window.scrollTo({ top: 0 });
    setMenuOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    document.body.style.overflow = menuOpen ? "hidden" : "";
    return () => {
      document.body.style.overflow = "";
    };
  }, [menuOpen]);

  useEffect(() => {
    if (!isAuthenticated && location.pathname === "/") {
      clearLogoutRedirect();
    }
  }, [isAuthenticated, location.pathname]);

  return (
    <div className="relative min-h-screen overflow-x-hidden">
      <div className="pointer-events-none fixed inset-0 -z-10">
        <div className="bg-grid mask-fade absolute inset-0 animate-grid-pan opacity-60" />
        <motion.div
          className="absolute -left-40 -top-40 h-[520px] w-[520px] rounded-full bg-cyan/20 blur-[120px]"
          animate={{ x: [0, 60, 0], y: [0, 40, 0] }}
          transition={{ duration: 18, repeat: Infinity, ease: "easeInOut" }}
        />
        <motion.div
          className="absolute -right-40 top-1/3 h-[520px] w-[520px] rounded-full bg-violet/20 blur-[120px]"
          animate={{ x: [0, -50, 0], y: [0, -60, 0] }}
          transition={{ duration: 22, repeat: Infinity, ease: "easeInOut" }}
        />
      </div>

      <motion.div
        className="fixed inset-x-0 top-0 z-50 h-[2px] origin-left bg-gradient-to-r from-cyan to-violet"
        style={{ scaleX: progress }}
      />

      <header
        className={`sticky top-0 z-40 transition-all duration-300 ${
          scrolled || menuOpen
            ? "border-b border-line bg-void/85 shadow-[0_10px_40px_-24px_rgba(0,0,0,0.8)] backdrop-blur-2xl"
            : "border-b border-white/[0.04] bg-void/40 backdrop-blur-md"
        }`}
      >
        <div className="relative mx-auto flex h-[4.25rem] max-w-7xl items-center justify-between gap-4 px-4 sm:px-6">
          <Logo />

          {/* Absolutely centered so side actions never shove the links */}
          <nav className="pointer-events-none absolute inset-x-0 top-1/2 hidden -translate-y-1/2 justify-center lg:flex">
            <div className="pointer-events-auto flex items-center gap-0.5 rounded-full border border-white/[0.07] bg-deep/70 px-1.5 py-1 shadow-[inset_0_1px_0_rgba(255,255,255,0.04)] backdrop-blur-xl">
              {siteLinks.map(({ to, label }) => (
                <SiteLink key={to} to={to} label={label} end={to === "/"} />
              ))}
            </div>
          </nav>

          <div className="relative z-10 flex items-center justify-end gap-2 sm:gap-2.5">
            <div className={isAuthenticated ? "hidden 2xl:block" : undefined}>
              <ApiStatus />
            </div>
            {isAuthenticated && (
              <div className="hidden lg:block">
                <AnalyticsMenu />
              </div>
            )}
            <AuthControls />
            <button
              type="button"
              className="inline-flex h-10 w-10 items-center justify-center rounded-full border border-line bg-white/[0.03] text-fg transition hover:border-cyan/35 hover:text-cyan lg:hidden"
              aria-expanded={menuOpen}
              aria-label={menuOpen ? "Close menu" : "Open menu"}
              onClick={() => setMenuOpen((v) => !v)}
            >
              {menuOpen ? <X size={18} /> : <Menu size={18} />}
            </button>
          </div>
        </div>

        <AnimatePresence>
          {menuOpen && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: "auto" }}
              exit={{ opacity: 0, height: 0 }}
              transition={{ duration: 0.22 }}
              className="overflow-hidden border-t border-line lg:hidden"
            >
              <div className="mx-auto max-w-7xl space-y-5 px-4 py-5 sm:px-6">
                <div>
                  <p className="mb-2 px-1 font-mono text-[10px] uppercase tracking-[0.18em] text-muted">
                    Explore
                  </p>
                  <ul className="grid gap-1.5">
                    {siteLinks.map(({ to, label, icon }) => (
                      <li key={to}>
                        <MobileLink to={to} label={label} icon={icon} end={to === "/"} />
                      </li>
                    ))}
                  </ul>
                </div>

                {isAuthenticated && (
                  <div>
                    <p className="mb-2 px-1 font-mono text-[10px] uppercase tracking-[0.18em] text-muted">
                      Analytics
                    </p>
                    <ul className="grid gap-1.5 sm:grid-cols-2">
                      {analyticsLinks.map(({ to, label, icon }) => (
                        <li key={to}>
                          <MobileLink to={to} label={label} icon={icon} />
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                {!isAuthenticated && !CURSOR_APP && (
                  <NavLink
                    to="/login"
                    className="flex items-center justify-center gap-2 rounded-2xl bg-gradient-to-r from-cyan to-violet px-4 py-3 text-sm font-semibold text-void shadow-glow"
                  >
                    <LogIn size={16} />
                    Sign in for analytics
                  </NavLink>
                )}
                {CURSOR_APP && (
                  <NavLink
                    to="/dashboard"
                    className="flex items-center justify-center gap-2 rounded-2xl bg-gradient-to-r from-cyan to-violet px-4 py-3 text-sm font-semibold text-void shadow-glow"
                  >
                    <Gauge size={16} />
                    Open analytics
                  </NavLink>
                )}
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </header>

      {usingSampleData && (
        <div className="border-b border-cyan/20 bg-cyan/[0.07] px-4 py-2 text-center text-xs text-cyan sm:text-sm">
          ML mode — late-delivery, duration, inventory and anomaly scores come from trained SCOPE
          models (precomputed for hosting). Document Q&A uses the bundled policy corpus.
        </div>
      )}

      <main className="mx-auto max-w-7xl px-4 pb-20 pt-8 sm:px-6">
        <Routes>
          <Route element={<PageShell />}>
            <Route path="/" element={<Overview />} />
            <Route path="/about" element={<About />} />
            <Route path="/how-it-works" element={<HowItWorks />} />
            <Route path="/business" element={<Business />} />
            <Route path="/contact" element={<Contact />} />
            <Route
              path="/login"
              element={CURSOR_APP ? <Navigate to="/dashboard" replace /> : <Login />}
            />
            <Route element={<ProtectedRoute />}>
              <Route path="/dashboard" element={<Dashboard />} />
              <Route path="/orders" element={<Orders />} />
              <Route path="/vendors" element={<Vendors />} />
              <Route path="/risk" element={<Risk />} />
              <Route path="/documents" element={<Documents />} />
              <Route path="/investigate" element={<Investigate />} />
              <Route path="/evidence" element={<Evidence />} />
            </Route>
            <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
        </Routes>
      </main>

      <footer className="border-t border-line">
        <div className="mx-auto grid max-w-7xl gap-8 px-4 py-10 sm:px-6 md:grid-cols-[1.2fr_1fr_1fr]">
          <div>
            <p className="font-display text-lg font-semibold">SCOPE</p>
            <p className="mt-2 max-w-sm text-sm leading-relaxed text-muted">
              Supply Chain Operations and Predictive Evidence System — Institute of Data Sciences · UET
              Lahore
            </p>
          </div>
          <div>
            <p className="font-mono text-[11px] uppercase tracking-wider text-muted">Site</p>
            <ul className="mt-3 space-y-2 text-sm">
              {siteLinks.map((l) => (
                <li key={l.to}>
                  <Link to={l.to} className="text-fg/80 hover:text-cyan">
                    {l.label}
                  </Link>
                </li>
              ))}
            </ul>
          </div>
          <div>
            <p className="font-mono text-[11px] uppercase tracking-wider text-muted">Get started</p>
            <ul className="mt-3 space-y-2 text-sm">
              <li>
                <Link to={CURSOR_APP ? "/dashboard" : "/login"} className="text-fg/80 hover:text-cyan">
                  {CURSOR_APP ? "Open analytics" : "Sign in for analytics"}
                </Link>
              </li>
              <li>
                <Link to="/contact" className="text-fg/80 hover:text-cyan">
                  Contact for business analysis
                </Link>
              </li>
              <li>
                <Link to="/how-it-works" className="text-fg/80 hover:text-cyan">
                  How to use SCOPE
                </Link>
              </li>
            </ul>
          </div>
        </div>
      </footer>
    </div>
  );
}
