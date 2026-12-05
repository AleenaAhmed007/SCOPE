import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import { ArrowRight, GraduationCap, ShieldCheck, Target, Users } from "lucide-react";
import { fadeUp, stagger } from "../components/ui";

const team = [
  ["Amna Naveed", "2024-DS-42"],
  ["Zartashia Naz", "2024-DS-13"],
  ["Seerat Fatima", "2024-DS-32"],
  ["Aleena Ahmed", "2024-DS-09"],
];

const pillars = [
  {
    icon: Target,
    title: "Mission",
    text: "Help analysts spot supply-chain disruption earlier — with numbers and clauses they can verify, not free-form model guesses.",
  },
  {
    icon: ShieldCheck,
    title: "Evidence first",
    text: "Every finding is written to an Evidence Ledger and checked against its source before it reaches a report.",
  },
  {
    icon: GraduationCap,
    title: "Built at UET",
    text: "SCOPE is a research project from the Institute of Data Sciences, University of Engineering & Technology, Lahore.",
  },
];

export default function About() {
  return (
    <div className="space-y-16 pb-8">
      <motion.section variants={stagger} initial="hidden" animate="show" className="max-w-3xl">
        <motion.p variants={fadeUp} className="eyebrow">
          About us
        </motion.p>
        <motion.h1
          variants={fadeUp}
          className="mt-3 font-display text-4xl font-semibold tracking-tight sm:text-5xl"
        >
          Who builds <span className="text-gradient">SCOPE</span>
        </motion.h1>
        <motion.p variants={fadeUp} className="mt-5 text-lg leading-relaxed text-muted">
          SCOPE — Supply Chain Operations and Predictive Evidence System — combines machine learning,
          hybrid document retrieval, and a verified agent workflow so risk reports stay grounded in
          real operational data and policy text.
        </motion.p>
      </motion.section>

      <div className="grid gap-4 md:grid-cols-3">
        {pillars.map((p, i) => (
          <motion.div
            key={p.title}
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.08 * i, duration: 0.45 }}
            className="panel"
          >
            <span className="grid h-10 w-10 place-items-center rounded-xl bg-cyan/10 text-cyan ring-1 ring-cyan/20">
              <p.icon size={18} />
            </span>
            <h2 className="mt-4 font-display text-lg font-semibold">{p.title}</h2>
            <p className="mt-2 text-sm leading-relaxed text-muted">{p.text}</p>
          </motion.div>
        ))}
      </div>

      <section>
        <div className="mb-6 flex items-center gap-2">
          <Users size={18} className="text-cyan" />
          <h2 className="font-display text-2xl font-semibold tracking-tight">Project team</h2>
        </div>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {team.map(([name, id]) => (
            <div key={id} className="panel py-4">
              <p className="font-display font-semibold">{name}</p>
              <p className="mt-1 font-mono text-xs text-muted">{id}</p>
            </div>
          ))}
        </div>
        <p className="mt-4 text-sm text-muted">
          Supervised by <span className="text-fg">Ms. Manal Iftikhar</span> · Institute of Data Sciences ·
          UET Lahore
        </p>
      </section>

      <div className="flex flex-wrap gap-3">
        <Link to="/how-it-works" className="btn-primary">
          How SCOPE works <ArrowRight size={16} />
        </Link>
        <Link to="/contact" className="btn-ghost">
          Contact the team
        </Link>
      </div>
    </div>
  );
}
