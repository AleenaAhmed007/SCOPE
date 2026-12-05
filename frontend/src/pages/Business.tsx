import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import {
  ArrowRight,
  BarChart3,
  Building2,
  Clock,
  FileSearch,
  LineChart,
  ShieldCheck,
} from "lucide-react";
import { fadeUp, stagger } from "../components/ui";

const offers = [
  {
    icon: BarChart3,
    title: "Late-delivery & risk analysis",
    text: "Score shipments and suppliers before disruption hits inventory and customer SLAs.",
  },
  {
    icon: LineChart,
    title: "Demand & duration foresight",
    text: "Forecast volume and estimate delivery duration with schedule-aware models.",
  },
  {
    icon: FileSearch,
    title: "Contract-aware answers",
    text: "Pull penalty clauses and policy text for vendors already flagged by the ML layer.",
  },
  {
    icon: ShieldCheck,
    title: "Audit-ready evidence",
    text: "Keep a ledger of claims with checker status — useful for reviews, defence, and hand-off.",
  },
];

const audiences = [
  "Procurement and logistics analysts tracking vendor reliability",
  "Operations teams preparing weekly disruption briefings",
  "Students and researchers studying grounded agentic AI on real tabular + document stacks",
];

export default function Business() {
  return (
    <div className="space-y-16 pb-8">
      <motion.section variants={stagger} initial="hidden" animate="show" className="max-w-3xl">
        <motion.p variants={fadeUp} className="eyebrow">
          For your business
        </motion.p>
        <motion.h1
          variants={fadeUp}
          className="mt-3 font-display text-4xl font-semibold tracking-tight sm:text-5xl"
        >
          Business analysis with <span className="text-gradient">traceable proof</span>
        </motion.h1>
        <motion.p variants={fadeUp} className="mt-5 text-lg leading-relaxed text-muted">
          SCOPE is built for teams that need more than a dashboard chart — you get predictions,
          document citations, and a checker trail that explains why a risk was raised.
        </motion.p>
      </motion.section>

      <div className="grid gap-4 md:grid-cols-2">
        {offers.map((o, i) => (
          <motion.div
            key={o.title}
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.06 * i, duration: 0.45 }}
            className="panel"
          >
            <span className="grid h-10 w-10 place-items-center rounded-xl bg-violet/10 text-violet-soft ring-1 ring-violet/25">
              <o.icon size={18} />
            </span>
            <h2 className="mt-4 font-display text-lg font-semibold">{o.title}</h2>
            <p className="mt-2 text-sm leading-relaxed text-muted">{o.text}</p>
          </motion.div>
        ))}
      </div>

      <section className="panel overflow-hidden">
        <div className="flex flex-wrap items-start justify-between gap-6">
          <div className="max-w-xl">
            <div className="flex items-center gap-2 text-cyan">
              <Building2 size={18} />
              <p className="eyebrow">Who it helps</p>
            </div>
            <ul className="mt-4 space-y-3 text-sm text-muted">
              {audiences.map((a) => (
                <li key={a} className="flex gap-2">
                  <Clock size={14} className="mt-0.5 shrink-0 text-cyan" />
                  <span>{a}</span>
                </li>
              ))}
            </ul>
          </div>
          <div className="rounded-2xl border border-dashed border-cyan/30 bg-cyan/[0.05] p-5 sm:min-w-[240px]">
            <p className="font-mono text-[11px] uppercase tracking-wider text-cyan">Next step</p>
            <p className="mt-2 font-display text-xl font-semibold">Talk to the team</p>
            <p className="mt-2 text-sm text-muted">
              Share your use case — demos and academic collaborations welcome.
            </p>
            <Link to="/contact" className="btn-primary mt-4 w-full">
              Contact us <ArrowRight size={16} />
            </Link>
          </div>
        </div>
      </section>

      <div className="flex flex-wrap gap-3">
        <Link to="/login" state={{ from: "/dashboard" }} className="btn-primary">
          Sign in for analytics <ArrowRight size={16} />
        </Link>
        <Link to="/how-it-works" className="btn-ghost">
          See how it works
        </Link>
      </div>
    </div>
  );
}
