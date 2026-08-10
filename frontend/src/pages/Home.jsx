/**
 * Home.jsx — Hope Rise Style Editorial Landing Page
 * Enhanced with Motion Engineering: Spring Hover Cards, Rolling Odometer, Segmented Tabs, Center Carousel, Floating Avatars & 3D Perspective Flips
 */

import { useState, useEffect } from "react";
import { Link } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import {
  RollingNumber,
  SpringHoverCard,
  TabSelector,
  CenterCarousel,
  FloatingAvatar,
  PerspectiveFlip,
} from "../components/motion";

const fadeUp = {
  hidden: { opacity: 0, y: 24 },
  visible: (i = 0) => ({
    opacity: 1,
    y: 0,
    transition: { delay: i * 0.08, duration: 0.5, ease: "easeOut" },
  }),
};

const visionaryQuotes = [
  { id: 1, quote: "Every student who drops out leaves behind a story we failed to read in time.", author: "Sentinel Vision", tag: "#EducationPreservation" },
  { id: 2, quote: "The task of the modern educator is to irrigate deserts before they dry.", author: "C.S. Lewis", tag: "#EarlyIntervention" },
  { id: 3, quote: "Preventing a single dropout preserves a lifetime of human potential.", author: "Retention Philosophy", tag: "#CohortRetention" },
  { id: 4, quote: "Education is not the filling of a pail, but the lighting of a fire.", author: "W.B. Yeats", tag: "#StudentMentorship" },
  { id: 5, quote: "Data-driven early warnings give mentors the foresight to act before it's too late.", author: "Decision Support", tag: "#RiskIntelligence" },
  { id: 6, quote: "True leadership in education is protecting the students who are slipping away unnoticed.", author: "Mentor Leadership", tag: "#ProactiveSupport" },
];

const capabilitiesStrip = [
  "⚡ Attendance Streak Tracking",
  "📊 Random Forest AI Scoring",
  "🤝 Parent Counseling Logs",
  "💰 Fee Defaulter Warnings",
  "🛡️ SHAP Feature Explanations",
  "📈 Midterm Academic Trends",
];

const features = [
  { icon: "🔍", title: "Early Risk Detection", desc: "Surface subtle risk signals from attendance trends, marks, and fees before disengagement occurs.", tag: "#AI Warnings", color: "bg-amber-100 text-amber-800" },
  { icon: "📊", title: "Quantified AI Scoring", desc: "Data-driven dropout risk probability scores — calculated with machine learning precision.", tag: "#RandomForest", color: "bg-blue-100 text-blue-800" },
  { icon: "🤝", title: "Intervention Tracking", desc: "Log counseling sessions, mentor meetings, and financial support actions in one place.", tag: "#Mentorship", color: "bg-emerald-100 text-emerald-800" },
  { icon: "⚡", title: "Real-time Alerts", desc: "Instant notifications for 3-day absence streaks, grade drops, and fee payment delays.", tag: "#LiveAlerts", color: "bg-rose-100 text-rose-800" },
  { icon: "📈", title: "Longitudinal Trends", desc: "Visualize academic and attendance trajectories over time to spot decline early.", tag: "#Recharts", color: "bg-purple-100 text-purple-800" },
  { icon: "🛡️", title: "Actionable Insights", desc: "Clear, decision-support insight cards designed for teachers, not data scientists.", tag: "#SHAP Explainability", color: "bg-teal-100 text-teal-800" },
];

const simulatorTabs = [
  { id: "General", label: "General Cohort" },
  { id: "Freshmen", label: "At-Risk Freshmen" },
  { id: "Recovery", label: "Recovery Stage" },
];

export default function Home() {
  const [attendance, setAttendance] = useState(65);
  const [marks, setMarks] = useState(48);
  const [feeOverdue, setFeeOverdue] = useState(true);
  const [activeSimTab, setActiveSimTab] = useState("General");
  const [visionMode, setVisionMode] = useState("carousel"); // 'carousel' or 'marquee'

  const handleTabChange = (tabId) => {
    setActiveSimTab(tabId);
    if (tabId === "General") {
      setAttendance(65);
      setMarks(48);
      setFeeOverdue(true);
    } else if (tabId === "Freshmen") {
      setAttendance(45);
      setMarks(38);
      setFeeOverdue(true);
    } else if (tabId === "Recovery") {
      setAttendance(88);
      setMarks(72);
      setFeeOverdue(false);
    }
  };

  const inlineSignals = [
    { icon: "🛡️", label: "AI Risk Shield", metric: "94.2% Precision", color: "bg-emerald-500/20 text-emerald-300 border-emerald-500/30" },
    { icon: "⚡", label: "Absence Streak Alert", metric: "3-Day Trigger", color: "bg-rose-500/20 text-rose-300 border-rose-500/30" },
    { icon: "🤝", label: "Mentorship Logging", metric: "+18% Retention", color: "bg-blue-500/20 text-blue-300 border-blue-500/30" },
    { icon: "📊", label: "RandomForest Scoring", metric: "Live Model", color: "bg-amber-500/20 text-amber-300 border-amber-500/30" },
  ];

  const [signalIndex, setSignalIndex] = useState(0);

  useEffect(() => {
    const timer = setInterval(() => {
      setSignalIndex((prev) => (prev + 1) % inlineSignals.length);
    }, 2800);
    return () => clearInterval(timer);
  }, []);

  const [mobileNavOpen, setMobileNavOpen] = useState(false);

  const calcRisk = () => {
    let score = (100 - attendance) * 0.45 + (100 - marks) * 0.45 + (feeOverdue ? 15 : 0);
    score = Math.min(99, Math.max(5, Math.round(score)));
    if (score >= 65) return { score, level: "High Risk", bg: "bg-rose-100 text-rose-800 border-rose-300", meter: "bg-rose-500" };
    if (score >= 35) return { score, level: "Medium Risk", bg: "bg-amber-100 text-amber-800 border-amber-300", meter: "bg-amber-500" };
    return { score, level: "Low Risk", bg: "bg-emerald-100 text-emerald-800 border-emerald-300", meter: "bg-emerald-500" };
  };

  const risk = calcRisk();

  return (
    <div className="bg-[#FAF6F0] text-stone-900 font-sans selection:bg-emerald-500/20 selection:text-emerald-900 min-h-screen overflow-x-hidden">
      {/* ═══════════════════════════════════════════════════
          NAVBAR (RESPONSIVE WITH MOBILE HAMBURGER DRAWER)
          ═══════════════════════════════════════════════════ */}
      <motion.nav
        className="max-w-7xl mx-auto px-6 py-6 flex items-center justify-between relative z-30"
        initial={{ y: -20, opacity: 0 }}
        animate={{ y: 0, opacity: 1 }}
        transition={{ duration: 0.5 }}
      >
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-full bg-stone-900 text-white flex items-center justify-center text-xs font-bold tracking-tighter">
            S
          </div>
          <span className="font-bold text-sm tracking-widest uppercase text-stone-900">
            Sentinel
          </span>
        </div>

        <div className="hidden md:flex items-center gap-8 text-[11px] font-bold tracking-widest uppercase text-stone-600">
          <a href="#vision" className="hover:text-stone-900 transition-colors">Who We Are</a>
          <a href="#simulator" className="hover:text-stone-900 transition-colors">AI Simulator</a>
          <a href="#what-we-do" className="hover:text-stone-900 transition-colors">What We Do</a>
          <a href="#features" className="hover:text-stone-900 transition-colors">Capabilities</a>
          <a href="#quotes-marquee" className="hover:text-stone-900 transition-colors">Vision</a>
        </div>

        <div className="flex items-center gap-3">
          <Link
            to="/dashboard"
            className="hidden sm:inline-flex px-6 py-2.5 rounded-full border border-stone-300 text-stone-900 text-[11px] font-bold tracking-widest uppercase hover:bg-stone-900 hover:text-white transition-all shadow-sm"
          >
            Dashboard Roster ↗
          </Link>

          {/* Mobile Hamburger Button */}
          <button
            onClick={() => setMobileNavOpen(!mobileNavOpen)}
            className="md:hidden w-10 h-10 rounded-full border border-stone-300 flex items-center justify-center text-stone-800 hover:bg-stone-200"
            title="Toggle Menu"
          >
            {mobileNavOpen ? "✕" : "☰"}
          </button>
        </div>

        {/* Mobile Navigation Drawer */}
        <AnimatePresence>
          {mobileNavOpen && (
            <motion.div
              initial={{ opacity: 0, y: -10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -10 }}
              className="absolute top-20 left-6 right-6 bg-white border border-stone-300 rounded-3xl p-6 shadow-2xl md:hidden z-50 flex flex-col gap-4 text-xs font-bold uppercase tracking-wider text-stone-800"
            >
              <a href="#vision" onClick={() => setMobileNavOpen(false)} className="py-2 border-b border-stone-100">Who We Are</a>
              <a href="#simulator" onClick={() => setMobileNavOpen(false)} className="py-2 border-b border-stone-100">AI Simulator</a>
              <a href="#what-we-do" onClick={() => setMobileNavOpen(false)} className="py-2 border-b border-stone-100">What We Do</a>
              <a href="#features" onClick={() => setMobileNavOpen(false)} className="py-2 border-b border-stone-100">Capabilities</a>
              <a href="#quotes-marquee" onClick={() => setMobileNavOpen(false)} className="py-2 border-b border-stone-100">Vision</a>
              <Link
                to="/dashboard"
                onClick={() => setMobileNavOpen(false)}
                className="mt-2 py-3 rounded-full bg-stone-900 hover:bg-stone-800 text-white text-center font-bold"
              >
                Enter Dashboard Roster ↗
              </Link>
            </motion.div>
          )}
        </AnimatePresence>
      </motion.nav>

      {/* ═══════════════════════════════════════════════════
          HERO SECTION WITH DYNAMIC INLINE RISK INTELLIGENCE TICKER PILL
          ═══════════════════════════════════════════════════ */}
      <section className="pt-12 pb-20 px-6 max-w-7xl mx-auto text-center relative">
        <motion.div initial={{ opacity: 0, scale: 0.95 }} animate={{ opacity: 1, scale: 1 }} transition={{ duration: 0.5 }}>
          <span className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-emerald-100 text-emerald-800 text-[11px] font-bold uppercase tracking-widest mb-6">
            <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
            AI Student Risk Intelligence
          </span>
        </motion.div>

        <motion.h1
          className="font-extrabold text-stone-900 tracking-tight leading-[1.05]"
          style={{ fontSize: "clamp(3rem, 7.5vw, 6.5rem)" }}
          initial={{ opacity: 0, y: 30 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.7 }}
        >
          Sentinel{" "}
          <span className="inline-block align-middle mx-1 md:mx-3 my-1 w-24 h-12 md:w-44 md:h-20 rounded-full overflow-hidden border-2 border-stone-900/10 shadow-md">
            <img src="/hero-mentor-mf.png" alt="Male mentor supporting female student" className="w-full h-full object-cover" />
          </span>{" "}
          Support
          <br />
          is Early Action
        </motion.h1>

        <motion.p
          className="mt-6 text-base md:text-xl text-stone-600 max-w-2xl mx-auto leading-relaxed font-medium"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.15 }}
        >
          Transform attendance, academic performance, and fee payment signals into early warning intelligence — before dropouts happen.
        </motion.p>

        <motion.div
          className="mt-10 flex flex-col sm:flex-row items-center justify-center gap-4"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.25, duration: 0.5 }}
        >
          <Link
            to="/dashboard"
            className="w-full sm:w-auto text-center px-8 py-3.5 bg-stone-900 hover:bg-stone-800 text-white rounded-full text-xs font-bold tracking-widest uppercase transition-all shadow-lg shadow-stone-900/20 hover:scale-105 active:scale-95"
          >
            Enter Dashboard →
          </Link>
          <a
            href="#simulator"
            className="w-full sm:w-auto justify-center group px-6 py-3.5 rounded-full border border-stone-300 hover:border-stone-400 text-stone-800 text-xs font-bold tracking-widest uppercase flex items-center gap-2 transition-all hover:bg-stone-200/50"
          >
            <span>Try AI Risk Simulator</span>
            <div className="w-6 h-6 rounded-full border border-stone-400 flex items-center justify-center group-hover:translate-x-0.5 transition-transform">
              ⚡
            </div>
          </a>
        </motion.div>
      </section>

      {/* ═══════════════════════════════════════════════════
          DYNAMIC TRUST STRIP
          ═══════════════════════════════════════════════════ */}
      <section className="border-y border-stone-300/70 py-6 px-6 bg-[#F6F1EA]/60 overflow-hidden relative">
        <div className="max-w-7xl mx-auto flex flex-col md:flex-row items-center justify-between gap-6 text-xs font-bold tracking-widest uppercase text-stone-600">
          <motion.div 
            className="flex items-center gap-3 shrink-0"
            initial={{ opacity: 0, x: -20 }}
            whileInView={{ opacity: 1, x: 0 }}
            viewport={{ once: true }}
          >
            <div className="w-8 h-8 rounded-full border border-stone-400 flex items-center justify-center bg-white shadow-sm text-lg">⚡</div>
            <span className="text-stone-800">Early Warning Intelligence</span>
          </motion.div>

          <div className="flex-1 overflow-hidden relative w-full md:w-auto flex items-center md:justify-center mx-4 md:mx-8">
            <div className="flex items-center gap-12 whitespace-nowrap animate-marquee opacity-80 hover:opacity-100 transition-opacity duration-500">
               {[...Array(3)].map((_, i) => (
                  <div key={i} className="flex items-center gap-12">
                    <span className="font-extrabold tracking-tighter text-sm text-stone-800 flex items-center gap-2 hover:text-emerald-700 transition-colors cursor-default"><span className="text-emerald-500">✦</span> SUPABASE</span>
                    <span className="font-extrabold tracking-tighter text-sm text-stone-800 flex items-center gap-2 hover:text-blue-700 transition-colors cursor-default"><span className="text-blue-500">✦</span> FASTAPI</span>
                    <span className="font-extrabold tracking-tighter text-sm text-stone-800 flex items-center gap-2 hover:text-rose-700 transition-colors cursor-default"><span className="text-rose-500">✦</span> RECHARTS</span>
                    <span className="font-extrabold tracking-tighter text-sm text-stone-800 flex items-center gap-2 hover:text-amber-700 transition-colors cursor-default"><span className="text-amber-500">✦</span> SCIKIT-LEARN</span>
                  </div>
               ))}
            </div>
            <div className="absolute inset-y-0 left-0 w-16 bg-gradient-to-r from-[#F6F1EA] to-transparent z-10" />
            <div className="absolute inset-y-0 right-0 w-16 bg-gradient-to-l from-[#F6F1EA] to-transparent z-10" />
          </div>

          <motion.a 
            href="#what-we-do" 
            className="flex items-center gap-2 text-stone-700 hover:text-stone-900 transition-colors shrink-0 group"
            initial={{ opacity: 0, x: 20 }}
            whileInView={{ opacity: 1, x: 0 }}
            viewport={{ once: true }}
          >
            <span className="group-hover:-translate-y-0.5 transition-transform duration-300">Scroll Down</span>
            <div className="w-8 h-8 rounded-full border border-stone-400 group-hover:border-stone-900 group-hover:bg-stone-900 group-hover:text-white flex items-center justify-center transition-all animate-bounce shadow-sm">
              ↓
            </div>
          </motion.a>
        </div>
      </section>

      {/* ═══════════════════════════════════════════════════
          INTERACTIVE AI RISK SIMULATOR (WITH ODOMETER ROLLING NUMBERS & TAB SELECTOR)
          ═══════════════════════════════════════════════════ */}
      <section id="simulator" className="py-12 sm:py-16 px-4 sm:px-6 max-w-5xl mx-auto">
        <motion.div
          className="bg-white rounded-[28px] sm:rounded-[36px] p-5 sm:p-8 md:p-12 border border-stone-200 shadow-xl relative overflow-hidden"
          initial={{ opacity: 0, y: 30 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
        >
          <div className="flex flex-col lg:flex-row items-start lg:items-center justify-between gap-6 mb-8">
            <div>
              <span className="px-3.5 py-1 rounded-full bg-stone-100 text-stone-800 text-[10px] font-bold uppercase tracking-widest border border-stone-200">
                Interactive Demonstration
              </span>
              <h3 className="text-2xl md:text-3xl font-extrabold text-stone-900 tracking-tight mt-2">
                Live AI Risk Simulator
              </h3>
              <p className="text-xs font-semibold text-stone-500 mt-1">
                Adjust student metrics or switch tabs to see real-time odometer risk scoring
              </p>
            </div>

            {/* Segmented Control Tab Switcher & Risk Probability Box */}
            <div className="flex flex-col sm:flex-row lg:flex-col items-start sm:items-center lg:items-end gap-3 w-full lg:w-auto">
              <TabSelector
                tabs={simulatorTabs}
                activeTab={activeSimTab}
                onChange={handleTabChange}
                layoutId="simTabPill"
                className="w-full sm:w-auto"
              />
              <div className="bg-[#FAF6F0] p-3.5 sm:p-4 rounded-2xl border border-stone-200 text-left sm:text-right w-full sm:w-auto lg:min-w-[220px] flex items-center sm:block justify-between">
                <span className={`px-3 py-1 rounded-full border text-[11px] sm:text-xs font-bold uppercase tracking-wider ${risk.bg}`}>
                  {risk.level}
                </span>
                <p className="text-xl sm:text-2xl font-extrabold font-mono text-stone-900 mt-0 sm:mt-2 flex items-center sm:justify-end gap-1">
                  <RollingNumber value={risk.score} suffix="%" className="text-xl sm:text-2xl font-extrabold text-stone-900" />
                  <span className="text-[11px] sm:text-xs font-sans text-stone-500 font-semibold ml-1">Probability</span>
                </p>
              </div>
            </div>
          </div>

          <div className="h-3 bg-stone-100 rounded-full overflow-hidden mb-8 p-0.5 border border-stone-200">
            <motion.div
              className={`h-full rounded-full ${risk.meter}`}
              animate={{ width: `${risk.score}%` }}
              transition={{ type: "spring", stiffness: 120, damping: 15 }}
            />
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            <div className="bg-[#FAF6F0] p-6 rounded-2xl border border-stone-200">
              <div className="flex justify-between text-xs font-bold text-stone-800 mb-3">
                <span>Attendance Rate</span>
                <RollingNumber value={attendance} suffix="%" className="font-mono text-emerald-600 font-extrabold text-xs" />
              </div>
              <input
                type="range" min="30" max="100" value={attendance}
                onChange={(e) => setAttendance(Number(e.target.value))}
                className="w-full accent-emerald-500 cursor-pointer"
              />
              <p className="text-[10px] font-semibold text-stone-400 mt-2">
                {attendance < 75 ? "⚠️ Below 75% requirement" : "✓ Satisfactory attendance"}
              </p>
            </div>

            <div className="bg-[#FAF6F0] p-6 rounded-2xl border border-stone-200">
              <div className="flex justify-between text-xs font-bold text-stone-800 mb-3">
                <span>Average Marks</span>
                <RollingNumber value={marks} suffix="%" className="font-mono text-emerald-600 font-extrabold text-xs" />
              </div>
              <input
                type="range" min="20" max="100" value={marks}
                onChange={(e) => setMarks(Number(e.target.value))}
                className="w-full accent-emerald-500 cursor-pointer"
              />
              <p className="text-[10px] font-semibold text-stone-400 mt-2">
                {marks < 40 ? "⚠️ Failing grade threshold" : "✓ Passing academic standing"}
              </p>
            </div>

            <div className="bg-[#FAF6F0] p-6 rounded-2xl border border-stone-200 flex flex-col justify-between">
              <div className="flex justify-between text-xs font-bold text-stone-800 mb-2">
                <span>Fee Payment Status</span>
                <span className="font-mono text-xs font-bold">{feeOverdue ? "Overdue" : "Paid"}</span>
              </div>
              <button
                onClick={() => setFeeOverdue(!feeOverdue)}
                className={`w-full py-2.5 rounded-full text-xs font-bold uppercase tracking-wider transition-all border ${
                  feeOverdue ? "bg-rose-100 text-rose-800 border-rose-300" : "bg-emerald-100 text-emerald-800 border-emerald-300"
                }`}
              >
                {feeOverdue ? "⚠️ Pending > 45 Days" : "✓ Fully Paid"}
              </button>
              <p className="text-[10px] font-semibold text-stone-400 mt-2 text-center">Click to toggle payment delay</p>
            </div>
          </div>
        </motion.div>
      </section>

      {/* ═══════════════════════════════════════════════════
          WHAT WE DO SECTION (SPRING HOVER CARDS & EXPANDING FAB)
          ═══════════════════════════════════════════════════ */}
      <section id="what-we-do" className="py-24 px-6 bg-[#FCFAF6]">
        <div className="max-w-7xl mx-auto">
          <div className="text-center max-w-3xl mx-auto mb-16">
            <span className="inline-block px-4 py-1.5 rounded-full bg-emerald-100 text-emerald-800 text-[11px] font-bold tracking-widest uppercase mb-4">
              What We Do
            </span>
            <h2 className="text-3xl md:text-5xl font-extrabold text-stone-900 tracking-tight leading-tight">
              Providing Hope And Help During Challenging Times
            </h2>
            <div className="mt-6 flex justify-center">
              <a href="#features" className="px-6 py-2.5 rounded-full border border-stone-300 hover:border-stone-900 text-stone-800 text-xs font-bold uppercase tracking-widest flex items-center gap-2 transition-all">
                <span>Learn More</span>
                <span className="w-5 h-5 rounded-full border border-stone-400 flex items-center justify-center text-[10px]">↗</span>
              </a>
            </div>
          </div>

          {/* 3 Spring Hover Cards with Expanding FAB Buttons */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            {/* Card 1 */}
            <SpringHoverCard
              actionText="Scan Risk"
              className="bg-white rounded-[36px] p-8 md:p-10 border border-stone-200 shadow-sm flex flex-col justify-between"
              fabColor="bg-stone-900 text-white hover:bg-emerald-500"
            >
              <div>
                <div className="w-12 h-12 rounded-2xl bg-amber-50 text-amber-700 flex items-center justify-center text-2xl mb-6 shadow-xs">
                  🔍
                </div>
                <h3 className="text-2xl font-extrabold text-stone-900 mb-3 tracking-tight">
                  Early Detection
                </h3>
                <p className="text-stone-600 text-sm leading-relaxed font-normal mb-8">
                  Identify subtle warning signs in attendance trends, academic performance drops, and fee payment delays before a student considers stepping away.
                </p>

                <div className="p-3.5 rounded-2xl bg-[#FAF6F0] border border-stone-200/80 flex items-center justify-between text-xs font-bold text-stone-700">
                  <span>Attendance & Marks</span>
                  <span className="font-mono text-emerald-600 font-extrabold">Live Scan</span>
                </div>
              </div>

              <div className="mt-12 pt-6 border-t border-stone-100 flex items-center justify-between">
                <span className="text-[11px] font-extrabold text-stone-400 uppercase tracking-widest">
                  # Risk Analysis
                </span>
              </div>
            </SpringHoverCard>

            {/* Card 2 (Highlighted Warm Cream Card) */}
            <SpringHoverCard
              actionText="Log Action"
              className="bg-[#F4EDE2] rounded-[36px] p-8 md:p-10 border-2 border-stone-300 shadow-md flex flex-col justify-between"
              fabColor="bg-stone-900 text-white hover:bg-stone-800"
            >
              <div className="absolute -top-3 right-8 bg-stone-900 text-white text-[9px] font-extrabold uppercase tracking-widest px-3 py-1 rounded-full shadow-sm">
                Active Pillar
              </div>

              <div>
                <div className="w-12 h-12 rounded-2xl bg-stone-900 text-white flex items-center justify-center text-2xl mb-6 shadow-md">
                  🤝
                </div>
                <h3 className="text-2xl font-extrabold text-stone-900 mb-3 tracking-tight">
                  Intervention Tracking
                </h3>
                <p className="text-stone-700 text-sm leading-relaxed font-medium mb-8">
                  Log counseling sessions, mentor discussions, and parent meetings. Track every intervention to measure what truly keeps students engaged.
                </p>

                <div className="flex items-center gap-2">
                  <span className="px-3 py-1 rounded-full bg-white text-stone-800 text-[11px] font-bold shadow-xs">
                    # Financial Aid
                  </span>
                  <span className="px-3 py-1 rounded-full bg-white text-stone-800 text-[11px] font-bold shadow-xs">
                    # Counseling
                  </span>
                </div>
              </div>

              <div className="mt-12 pt-6 border-t border-stone-300/80 flex items-center justify-between">
                <span className="text-[11px] font-extrabold text-stone-600 uppercase tracking-widest">
                  # Mentorship
                </span>
              </div>
            </SpringHoverCard>

            {/* Card 3 */}
            <SpringHoverCard
              actionText="View Insights"
              className="bg-white rounded-[36px] p-8 md:p-10 border border-stone-200 shadow-sm flex flex-col justify-between"
              fabColor="bg-stone-900 text-white hover:bg-emerald-500"
            >
              <div>
                <div className="w-12 h-12 rounded-2xl bg-blue-50 text-blue-700 flex items-center justify-center text-2xl mb-6 shadow-xs">
                  🛡️
                </div>
                <h3 className="text-2xl font-extrabold text-stone-900 mb-3 tracking-tight">
                  Decision Support
                </h3>
                <p className="text-stone-600 text-sm leading-relaxed font-normal mb-8">
                  Not just a raw dashboard. Clear, actionable insight cards designed specifically for teachers and mentors to make confident decisions.
                </p>

                <div className="flex items-center gap-3 bg-[#FAF6F0] p-3 rounded-2xl border border-stone-200/80">
                  <div className="flex -space-x-2">
                    <div className="w-7 h-7 rounded-full bg-emerald-500 text-white font-bold text-[10px] flex items-center justify-center border-2 border-white">S</div>
                    <div className="w-7 h-7 rounded-full bg-blue-500 text-white font-bold text-[10px] flex items-center justify-center border-2 border-white">M</div>
                    <div className="w-7 h-7 rounded-full bg-purple-500 text-white font-bold text-[10px] flex items-center justify-center border-2 border-white">A</div>
                  </div>
                  <span className="text-xs font-bold text-stone-700">Faculty Team</span>
                </div>
              </div>

              <div className="mt-12 pt-6 border-t border-stone-100 flex items-center justify-between">
                <span className="text-[11px] font-extrabold text-stone-400 uppercase tracking-widest">
                  # AI Insights
                </span>
              </div>
            </SpringHoverCard>
          </div>
        </div>
      </section>

      {/* ═══════════════════════════════════════════════════
          CAPABILITIES SECTION (WITH SPRING HOVER CARDS)
          ═══════════════════════════════════════════════════ */}
      <section id="features" className="py-24 px-6 bg-[#FAF6F0]">
        <div className="max-w-7xl mx-auto">
          <div className="text-center max-w-3xl mx-auto mb-16">
            <span className="inline-block px-4 py-1.5 rounded-full bg-emerald-100 text-emerald-800 text-[11px] font-bold tracking-widest uppercase mb-4">
              Capabilities
            </span>
            <h2 className="text-3xl md:text-5xl font-extrabold text-stone-900 tracking-tight">
              Intelligence That Makes A Difference
            </h2>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
            {features.map((f, i) => (
              <SpringHoverCard
                key={i}
                actionText="Explore"
                className="bg-white rounded-[36px] p-8 md:p-9 border border-stone-300 shadow-sm hover:shadow-2xl hover:border-stone-900 transition-all duration-300 flex flex-col justify-between overflow-hidden relative"
                fabColor="bg-stone-900 text-white hover:bg-emerald-500"
              >
                <div>
                  <div className="flex items-center justify-between mb-6">
                    <div className="w-13 h-13 rounded-2xl bg-[#FAF6F0] border border-stone-200 text-stone-900 group-hover:bg-stone-900 group-hover:text-white group-hover:border-stone-900 group-hover:scale-105 transition-all duration-300 flex items-center justify-center text-2xl shadow-xs">
                      {f.icon}
                    </div>
                    <span className={`px-3.5 py-1 rounded-full text-[10px] font-bold uppercase tracking-wider border border-stone-200/80 ${f.color}`}>
                      {f.tag}
                    </span>
                  </div>
                  <h3 className="font-extrabold text-xl text-stone-900 tracking-tight">
                    {f.title}
                  </h3>
                  <p className="mt-3 text-xs font-medium text-stone-600 leading-relaxed mb-8">
                    {f.desc}
                  </p>
                </div>

                <div className="pt-4 border-t border-stone-200 flex items-center justify-between">
                  <span className="text-[10px] font-bold uppercase tracking-widest text-stone-400 group-hover:text-stone-900 transition-colors">
                    Capability 0{i + 1}
                  </span>
                </div>
              </SpringHoverCard>
            ))}
          </div>
        </div>
      </section>

      {/* ═══════════════════════════════════════════════════
          VISION SECTION (WITH CENTER-FOCUSED CAROUSEL & 3D PERSPECTIVE FLIP)
          ═══════════════════════════════════════════════════ */}
      <section id="quotes-marquee" className="py-20 bg-[#F6F1EA]/80 overflow-hidden border-y border-stone-300/70 space-y-6">
        <div className="text-center max-w-3xl mx-auto px-6 mb-8">
          <span className="inline-block px-4 py-1.5 rounded-full bg-emerald-100 text-emerald-800 text-[11px] font-bold tracking-widest uppercase mb-3">
            Guiding Philosophy & Vision
          </span>
          <h2 className="text-3xl md:text-5xl font-extrabold text-stone-900 tracking-tight">
            Words That Drive Education Preservation
          </h2>
          
          {/* Mode Switcher with 3D Perspective Flip */}
          <div className="mt-6 flex items-center justify-center gap-4">
            <TabSelector
              tabs={[
                { id: "carousel", label: "Center-Focused Carousel" },
                { id: "marquee", label: "Continuous Marquee" },
              ]}
              activeTab={visionMode}
              onChange={(mode) => setVisionMode(mode)}
              layoutId="visionModePill"
            />
          </div>
        </div>

        {/* 3D Perspective Flip Container */}
        <PerspectiveFlip activeKey={visionMode} className="w-full">
          {visionMode === "carousel" ? (
            <CenterCarousel
              items={visionaryQuotes}
              renderItem={(item, isCenter) => (
                <div className="w-80 md:w-[420px] bg-white rounded-[32px] p-8 border border-stone-300 shadow-lg flex flex-col justify-between h-[300px]">
                  <div>
                    <div className="flex items-center justify-between mb-4">
                      <span className="px-3 py-1 rounded-full bg-[#FAF6F0] text-emerald-800 text-[10px] font-bold uppercase tracking-widest">
                        {item.tag}
                      </span>
                      <span className="text-[10px] font-bold uppercase tracking-widest text-emerald-600">
                        {isCenter ? "● Active Card" : "Side Preview"}
                      </span>
                    </div>

                    <blockquote className="font-serif italic text-stone-800 text-lg md:text-xl leading-relaxed">
                      "{item.quote}"
                    </blockquote>
                  </div>

                  <div className="pt-4 border-t border-stone-100 flex items-center justify-between">
                    <h4 className="font-bold text-stone-900 text-xs tracking-wide">
                      {item.author}
                    </h4>
                    <div className="w-7 h-7 rounded-full bg-stone-900 text-white flex items-center justify-center text-xs font-bold">
                      ↗
                    </div>
                  </div>
                </div>
              )}
            />
          ) : (
            <div className="relative w-full py-4">
              <div className="animate-marquee flex items-center gap-8 px-4">
                {[...visionaryQuotes, ...visionaryQuotes].map((item, index) => (
                  <div
                    key={`${item.id}-${index}`}
                    className="group shrink-0 w-80 md:w-[420px] bg-white rounded-[32px] p-8 border border-stone-300 shadow-sm transition-all duration-300 ease-out cursor-pointer hover:z-40 hover:scale-105 hover:-translate-y-3 hover:shadow-2xl hover:border-stone-900 hover:bg-[#FFFDF9]"
                  >
                    <div className="flex items-center justify-between mb-4">
                      <span className="px-3 py-1 rounded-full bg-[#FAF6F0] group-hover:bg-emerald-100 group-hover:text-emerald-800 text-stone-500 text-[10px] font-bold uppercase tracking-widest transition-colors">
                        {item.tag}
                      </span>
                      <div className="w-8 h-8 rounded-full border border-stone-200 group-hover:border-stone-900 group-hover:bg-stone-900 group-hover:text-white flex items-center justify-center text-stone-600 text-xs font-bold transition-colors">
                        ↗
                      </div>
                    </div>

                    <blockquote className="font-serif italic text-stone-800 group-hover:text-stone-950 text-lg md:text-xl leading-relaxed">
                      "{item.quote}"
                    </blockquote>

                    <div className="mt-6 pt-4 border-t border-stone-100 flex items-center justify-between">
                      <div>
                        <h4 className="font-bold text-stone-900 text-xs tracking-wide group-hover:text-emerald-700 transition-colors">
                          {item.author}
                        </h4>
                      </div>
                      <span className="text-[10px] font-bold uppercase tracking-widest text-emerald-600 group-hover:scale-110 transition-transform">
                        ● Vision Card
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </PerspectiveFlip>

        <div className="relative w-full py-2">
          <div className="flex items-center justify-center gap-4 flex-wrap max-w-6xl mx-auto px-6">
            {capabilitiesStrip.map((cap, i) => (
              <span
                key={i}
                className="px-4 py-2 rounded-full bg-white border border-stone-300 text-stone-800 text-xs font-bold uppercase tracking-wider shadow-xs hover:border-stone-900 hover:bg-stone-900 hover:text-white transition-all cursor-default"
              >
                {cap}
              </span>
            ))}
          </div>
        </div>
      </section>

      {/* ═══════════════════════════════════════════════════
          FOOTER
          ═══════════════════════════════════════════════════ */}
      <footer className="py-12 px-6 border-t border-stone-300 bg-[#FAF6F0]">
        <div className="max-w-7xl mx-auto flex flex-col md:flex-row items-center justify-between gap-4 text-xs font-semibold tracking-wider text-stone-600">
          <div className="flex items-center gap-2">
            <div className="w-6 h-6 rounded-full bg-stone-900 text-white flex items-center justify-center text-[10px] font-bold">
              S
            </div>
            <span className="font-bold text-stone-900 uppercase">2026 with Sentinel</span>
          </div>
          <p>© 2026 Sentinel System</p>
          <div className="flex items-center gap-6">
            <Link to="/dashboard" className="hover:text-stone-900 transition-colors uppercase">
              Dashboard
            </Link>
            <Link to="/login" className="hover:text-stone-900 transition-colors uppercase">
              Sign In
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
