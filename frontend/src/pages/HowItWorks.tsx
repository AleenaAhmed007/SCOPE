import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import {
  ArrowRight,
  BookOpenText,
  Bot,
  Database,
  LogIn,
  PenLine,
  Route,
  ScanSearch,
  ShieldCheck,
} from "lucide-react";
import { fadeUp, stagger } from "../components/ui";

const steps = [
  {
    n: "01",
    title: "Sign in",
    text: "Open the public home page, then sign in to unlock analytics dashboards and investigations.",
    icon: LogIn,
  },
  {
    n: "02",
    title: "Explore analytics",
    text: "Review orders, vendors, late-delivery risk, forecasts, and anomalies on the authenticated pages.",
    icon: Database,
  },
  {
    n: "03",
    title: "Ask a goal",
    text: "On Investigate, describe a disruption question in plain language — SCOPE plans the work for you.",
    icon: Bot,
  },
  {
    n: "04",
    title: "Verify evidence",
    text: "Open Evidence to see every claim, its source, and whether the Checker marked it supported.",
    icon: ShieldCheck,
  },
];

const agents = [
  { name: "Planner", icon: Route, text: "Breaks the goal into ordered sub-tasks" },
  { name: "Data", icon: Database, text: "Calls ML tools for metrics and predictions" },
  { name: "Document", icon: ScanSearch, text: "Retrieves cited clauses from contracts" },
  { name: "Writer", icon: PenLine, text: "Drafts the report from stored findings only" },
  { name: "Checker", icon: ShieldCheck, text: "Validates each claim against the ledger" },
];

export default function HowItWorks() {
  return (
    <div className="space-y-16 pb-8">
      <motion.section variants={stagger} initial="hidden" animate="show" className="max-w-3xl">
        <motion.p variants={fadeUp} className="eyebrow">
          How to use SCOPE
        </motion.p>
        <motion.h1
          variants={fadeUp}
          className="mt-3 font-display text-4xl font-semibold tracking-tight sm:text-5xl"
        >
          From a question to <span className="text-gradient">checked evidence</span>
        </motion.h1>
        <motion.p variants={fadeUp} className="mt-5 text-lg leading-relaxed text-muted">
          You do not need to wire models yourself. Sign in, open the tools you need, and let the agent
          graph collect numbers and clauses — then review what the Checker approved.
        </motion.p>
      </motion.section>

      <ol className="grid gap-4 md:grid-cols-2">
        {steps.map((s, i) => (
          <motion.li
            key={s.n}
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.06 * i, duration: 0.45 }}
            className="panel flex gap-4"
          >
            <span className="font-mono text-sm text-cyan">{s.n}</span>
            <div>
              <div className="flex items-center gap-2">
                <s.icon size={16} className="text-violet-soft" />
                <h2 className="font-display text-lg font-semibold">{s.title}</h2>
              </div>
              <p className="mt-2 text-sm leading-relaxed text-muted">{s.text}</p>
            </div>
          </motion.li>
        ))}
      </ol>

      <section>
        <div className="mb-6 flex items-center gap-2">
          <BookOpenText size={18} className="text-cyan" />
          <h2 className="font-display text-2xl font-semibold tracking-tight">Agent workflow</h2>
        </div>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          {agents.map((a) => (
            <div key={a.name} className="panel text-center">
              <span className="mx-auto grid h-11 w-11 place-items-center rounded-xl bg-raised text-cyan ring-1 ring-line">
                <a.icon size={18} />
              </span>
              <p className="mt-3 font-display font-semibold">{a.name}</p>
              <p className="mt-1 text-xs leading-relaxed text-muted">{a.text}</p>
            </div>
          ))}
        </div>
        <p className="mt-4 text-sm text-muted">
          Design rule: the LLM never calculates. Metrics come from deterministic code and trained models;
          the Checker confirms they were not altered in the narrative.
        </p>
      </section>

      <div className="flex flex-wrap gap-3">
        <Link to="/login" state={{ from: "/investigate" }} className="btn-primary">
          Sign in to investigate <ArrowRight size={16} />
        </Link>
        <Link to="/business" className="btn-ghost">
          For your business
        </Link>
      </div>
    </div>
  );
}
