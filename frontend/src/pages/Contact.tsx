import { FormEvent, useState } from "react";
import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import { ArrowRight, CheckCircle2, Mail, MapPin, Send, University } from "lucide-react";
import { sendContact } from "../api";
import { fadeUp, stagger } from "../components/ui";

export default function Contact() {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [topic, setTopic] = useState("Business analysis");
  const [message, setMessage] = useState("");
  const [sent, setSent] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (sending) return;
    setSending(true);
    setError("");
    try {
      await sendContact({ name, email, topic, message });
      setMessage("");
      setSent(true);
    } catch (err: any) {
      if (!err?.response) setError("Could not reach the server. Your message was not sent.");
      else if (err.response.status === 422) setError("Please check your details and try again.");
      else setError(err.message);
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="space-y-12 pb-8">
      <motion.section variants={stagger} initial="hidden" animate="show" className="max-w-3xl">
        <motion.p variants={fadeUp} className="eyebrow">
          Contact us
        </motion.p>
        <motion.h1
          variants={fadeUp}
          className="mt-3 font-display text-4xl font-semibold tracking-tight sm:text-5xl"
        >
          Let’s talk about <span className="text-gradient">your analysis needs</span>
        </motion.h1>
        <motion.p variants={fadeUp} className="mt-5 text-lg leading-relaxed text-muted">
          Questions about demos, academic use, or applying SCOPE-style evidence workflows to your
          supply chain — send a note and the team will follow up.
        </motion.p>
      </motion.section>

      <div className="grid gap-8 lg:grid-cols-[0.9fr_1.1fr]">
        <div className="space-y-4">
          <div className="panel flex gap-3">
            <span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-cyan/10 text-cyan">
              <University size={18} />
            </span>
            <div>
              <p className="font-display font-semibold">Institute of Data Sciences</p>
              <p className="mt-1 text-sm text-muted">UET Lahore · academic project SCOPE</p>
            </div>
          </div>
          <div className="panel flex gap-3">
            <span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-cyan/10 text-cyan">
              <MapPin size={18} />
            </span>
            <div>
              <p className="font-display font-semibold">Location</p>
              <p className="mt-1 text-sm text-muted">Lahore, Punjab, Pakistan</p>
            </div>
          </div>
          <div className="panel flex gap-3">
            <span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-cyan/10 text-cyan">
              <Mail size={18} />
            </span>
            <div>
              <p className="font-display font-semibold">Email</p>
              <a
                href="mailto:scope.ids@uet.edu.pk"
                className="mt-1 block text-sm text-cyan hover:underline"
              >
                scope.ids@uet.edu.pk
              </a>
              <p className="mt-1 text-xs text-muted">Placeholder contact for demos — update for production.</p>
            </div>
          </div>
          <Link to="/about" className="btn-ghost w-full">
            Meet the team <ArrowRight size={16} />
          </Link>
        </div>

        <div className="panel p-0 overflow-hidden">
          {sent ? (
            <motion.div
              initial={{ opacity: 0, scale: 0.98 }}
              animate={{ opacity: 1, scale: 1 }}
              className="flex flex-col items-center justify-center px-6 py-16 text-center"
            >
              <span className="grid h-14 w-14 place-items-center rounded-2xl bg-ok/10 text-ok ring-1 ring-ok/25">
                <CheckCircle2 size={28} />
              </span>
              <h2 className="mt-5 font-display text-2xl font-semibold">Message sent</h2>
              <p className="mt-2 max-w-sm text-sm text-muted">
                Thank you, {name}. The team will reply to {email}.
              </p>
              <button type="button" className="btn-ghost mt-6" onClick={() => setSent(false)}>
                Write another message
              </button>
            </motion.div>
          ) : (
            <form onSubmit={onSubmit} className="space-y-4 px-6 py-7 sm:px-8">
              <div>
                <label htmlFor="contact-name" className="mb-1.5 block text-sm text-muted">
                  Name
                </label>
                <input
                  id="contact-name"
                  className="field"
                  maxLength={100}
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  required
                  placeholder="Your name"
                />
              </div>
              <div>
                <label htmlFor="contact-email" className="mb-1.5 block text-sm text-muted">
                  Email
                </label>
                <input
                  id="contact-email"
                  type="email"
                  className="field"
                  maxLength={254}
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                  placeholder="you@company.com"
                />
              </div>
              <div>
                <label htmlFor="contact-topic" className="mb-1.5 block text-sm text-muted">
                  Topic
                </label>
                <select
                  id="contact-topic"
                  className="field"
                  value={topic}
                  onChange={(e) => setTopic(e.target.value)}
                >
                  <option>Business analysis</option>
                  <option>Product demo</option>
                  <option>Academic collaboration</option>
                  <option>Technical question</option>
                  <option>Other</option>
                </select>
              </div>
              <div>
                <label htmlFor="contact-message" className="mb-1.5 block text-sm text-muted">
                  Message
                </label>
                <textarea
                  id="contact-message"
                  className="field min-h-[120px] resize-y"
                  maxLength={5000}
                  value={message}
                  onChange={(e) => setMessage(e.target.value)}
                  required
                  placeholder="Tell us about your supply-chain analysis needs…"
                />
              </div>
              {error && (
                <p role="alert" className="rounded-xl bg-risk/10 px-4 py-3 text-sm text-risk ring-1 ring-risk/25">
                  {error}
                </p>
              )}
              <button type="submit" className="btn-primary w-full" disabled={sending}>
                {sending ? "Sending…" : "Send message"} <Send size={16} />
              </button>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}
