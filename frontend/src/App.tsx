import { useEffect, useState } from "react";
import { Link, NavLink, Navigate, Outlet, Route, Routes, useLocation } from "react-router-dom";
import { motion, useScroll, useSpring } from "framer-motion";
import {
  BookOpen,
  BrainCircuit,
  Briefcase,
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
import api from "./api";
import { clearLogoutRedirect, useAuth } from "./auth/AuthContext";
import ProtectedRoute from "./components/ProtectedRoute";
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
  { to: "/about", label: "About us", icon: Users },
  { to: "/how-it-works", label: "How to", icon: BookOpen },
  { to: "/business", label: "For business", icon: Briefcase },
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
      <span className="relative grid h-9 w-9 place-items-center rounded-xl bg-gradient-to-br from-cyan to-violet">
        <motion.span className="absolute inset-[3px] rounded-[9px] bg-void" initial={false} />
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
        <span className="block font-display text-lg font-bold tracking-tight">SCOPE</span>
        <span className="hidden font-mono text-[10px] uppercase tracking-widest text-muted sm:block">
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
      api
        .get("/health", { timeout: 4000 })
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
  return (
    <span className="hidden items-center gap-2 rounded-full border border-line bg-white/[0.03] px-3 py-1.5 font-mono text-[11px] text-muted xl:inline-flex">
      <span className="relative flex h-2 w-2">
        {ok && <span className={`absolute inline-flex h-full w-full animate-ping rounded-full ${color} opacity-60`} />}
        <span className={`relative inline-flex h-2 w-2 rounded-full ${color}`} />
      </span>
      {ok == null ? "checking" : ok ? "API online" : "API offline"}
    </span>
  );
}

function AuthControls() {
  const { isAuthenticated, user, logout } = useAuth();

  if (!isAuthenticated) {
    return (
      <NavLink to="/login" className="btn-primary shrink-0 px-3.5 py-1.5 text-[13px]">
        <LogIn size={14} />
        <span className="hidden sm:inline">Sign in</span>
      </NavLink>
    );
  }

  return (
    <div className="flex shrink-0 items-center gap-2">
      <span className="hidden max-w-[9rem] truncate font-mono text-[11px] text-muted lg:inline">
        {user?.name}
      </span>
      <button type="button" className="btn-ghost shrink-0 px-3 py-1.5 text-[13px]" onClick={() => logout("/")}>
        <LogOut size={14} />
        <span className="hidden sm:inline">Sign out</span>
      </button>
    </div>
  );
}

function NavPill({
  to,
  label,
  icon: Icon,
  end,
  layoutId,
  showLabel = true,
}: {
  to: string;
  label: string;
  icon: LucideIcon;
  end?: boolean;
  layoutId: string;
  showLabel?: boolean;
}) {
  return (
    <NavLink
      to={to}
      end={end}
      className={({ isActive }) =>
        `relative flex items-center gap-1.5 whitespace-nowrap rounded-full px-3 py-1.5 text-[13px] font-medium transition-colors ${
          isActive ? "text-void" : "text-muted hover:text-fg"
        }`
      }
    >
      {({ isActive }) => (
        <>
          {isActive && (
            <motion.span
              layoutId={layoutId}
              className="absolute inset-0 rounded-full bg-gradient-to-r from-cyan to-violet-soft"
              transition={{ type: "spring", stiffness: 420, damping: 34 }}
            />
          )}
          <Icon size={14} className="relative" />
          {showLabel && <span className="relative">{label}</span>}
        </>
      )}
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
          scrolled ? "border-b border-line bg-void/80 backdrop-blur-xl" : "border-b border-transparent"
        }`}
      >
        <div className="mx-auto flex max-w-7xl items-center gap-3 px-4 py-3 sm:px-6">
          <Logo />

          {/* Desktop site nav */}
          <nav className="ml-2 hidden flex-1 items-center gap-2 lg:flex">
            <ul className="flex items-center gap-0.5 rounded-full border border-line bg-surface/60 p-1 backdrop-blur">
              {siteLinks.map(({ to, label, icon }) => (
                <li key={to}>
                  <NavPill to={to} label={label} icon={icon} end={to === "/"} layoutId="site-nav-pill" />
                </li>
              ))}
            </ul>

            {isAuthenticated && (
              <ul className="no-scrollbar flex max-w-[46%] items-center gap-0.5 overflow-x-auto rounded-full border border-cyan/20 bg-cyan/[0.04] p-1 backdrop-blur">
                {analyticsLinks.map(({ to, label, icon }) => (
                  <li key={to}>
                    <NavPill to={to} label={label} icon={icon} layoutId="analytics-nav-pill" />
                  </li>
                ))}
              </ul>
            )}
          </nav>

          <div className="ml-auto flex items-center gap-2">
            <ApiStatus />
            <AuthControls />
            <button
              type="button"
              className="btn-ghost px-2.5 py-1.5 lg:hidden"
              aria-expanded={menuOpen}
              aria-label={menuOpen ? "Close menu" : "Open menu"}
              onClick={() => setMenuOpen((v) => !v)}
            >
              {menuOpen ? <X size={18} /> : <Menu size={18} />}
            </button>
          </div>
        </div>

        {/* Mobile / tablet menu */}
        {menuOpen && (
          <motion.div
            initial={{ opacity: 0, y: -6 }}
            animate={{ opacity: 1, y: 0 }}
            className="border-t border-line bg-void/95 px-4 py-4 backdrop-blur-xl lg:hidden"
          >
            <p className="mb-2 font-mono text-[10px] uppercase tracking-widest text-muted">Explore</p>
            <ul className="grid gap-1">
              {siteLinks.map(({ to, label, icon: Icon }) => (
                <li key={to}>
                  <NavLink
                    to={to}
                    end={to === "/"}
                    className={({ isActive }) =>
                      `flex items-center gap-2 rounded-xl px-3 py-2.5 text-sm ${
                        isActive ? "bg-cyan/15 text-cyan" : "text-fg/90 hover:bg-white/[0.04]"
                      }`
                    }
                  >
                    <Icon size={16} />
                    {label}
                  </NavLink>
                </li>
              ))}
            </ul>
            {isAuthenticated && (
              <>
                <p className="mb-2 mt-4 font-mono text-[10px] uppercase tracking-widest text-muted">
                  Analytics
                </p>
                <ul className="grid gap-1 sm:grid-cols-2">
                  {analyticsLinks.map(({ to, label, icon: Icon }) => (
                    <li key={to}>
                      <NavLink
                        to={to}
                        className={({ isActive }) =>
                          `flex items-center gap-2 rounded-xl px-3 py-2.5 text-sm ${
                            isActive ? "bg-cyan/15 text-cyan" : "text-fg/90 hover:bg-white/[0.04]"
                          }`
                        }
                      >
                        <Icon size={16} />
                        {label}
                      </NavLink>
                    </li>
                  ))}
                </ul>
              </>
            )}
          </motion.div>
        )}
      </header>

      <main className="mx-auto max-w-7xl px-4 pb-20 pt-8 sm:px-6">
        <Routes>
          <Route element={<PageShell />}>
            <Route path="/" element={<Overview />} />
            <Route path="/about" element={<About />} />
            <Route path="/how-it-works" element={<HowItWorks />} />
            <Route path="/business" element={<Business />} />
            <Route path="/contact" element={<Contact />} />
            <Route path="/login" element={<Login />} />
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
                <Link to="/login" className="text-fg/80 hover:text-cyan">
                  Sign in for analytics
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
