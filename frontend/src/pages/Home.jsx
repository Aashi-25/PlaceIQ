import { useState } from "react";
import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import { Card, buttonClass, inputClass } from "../components/Placement";
import { SpringHoverCard, TabSelector } from "../components/motion";

const features = [
  [
    "01",
    "Company eligibility",
    "See exactly which CGPA, board, backlog, branch or batch rule affects an opportunity.",
  ],
  [
    "02",
    "Opportunity lockout",
    "Separate campus policy restrictions from a student's technical capability.",
  ],
  [
    "03",
    "Recruitment history",
    "Connect historical OA and recruitment-round sheets without inventing missing outcomes.",
  ],
  [
    "04",
    "Practical next steps",
    "Find company-targeting and backlog-clearance actions grounded in current criteria.",
  ],
];

const educationQuotes = [
  {
    quote:
      "Education is not the learning of facts, but the training of the mind to think.",
    author: "Albert Einstein",
    tag: "Critical Thinking",
  },
  {
    quote:
      "The whole purpose of education is to turn mirrors into windows.",
    author: "Sydney J. Harris",
    tag: "Perspective",
  },
  {
    quote:
      "Intelligence plus character — that is the goal of true education.",
    author: "Martin Luther King Jr.",
    tag: "Character & Growth",
  },
  {
    quote:
      "Education is the most powerful weapon which you can use to change the world.",
    author: "Nelson Mandela",
    tag: "Empowerment",
  },
  {
    quote:
      "Learning gives creativity, creativity leads to thinking, thinking provides knowledge, knowledge makes you great.",
    author: "A. P. J. Abdul Kalam",
    tag: "Beyond Marks",
  },
];

export default function Home() {
  const [cgpa, setCgpa] = useState(8.7);
  const [backlogs, setBacklogs] = useState(0);
  const [tab, setTab] = useState("board");
  const board = 57;
  const blocked = cgpa < 7 || backlogs > 0 || (tab === "board" && board < 60);

  return (
    <div className="bg-[#FAF6F0] min-h-screen text-stone-900 overflow-x-hidden">
      <motion.nav
        initial={{ opacity: 0, y: -10 }}
        animate={{ opacity: 1, y: 0 }}
        className="max-w-7xl mx-auto px-4 sm:px-6 py-5 sm:py-7 flex items-center justify-between gap-4"
      >
        <Link
          to="/"
          className="font-extrabold uppercase tracking-widest flex items-center gap-2.5 sm:gap-3 text-sm sm:text-base shrink-0"
        >
          <span className="rounded-full bg-stone-900 text-white w-8 h-8 sm:w-9 sm:h-9 grid place-items-center text-xs sm:text-sm">
            P
          </span>
          PlaceIQ
        </Link>
        <div className="flex items-center gap-3 sm:gap-5">
          <a
            href="#eligibility"
            className="hidden sm:inline-flex items-center px-3 py-2 rounded-full text-xs font-bold uppercase tracking-wider text-stone-700 hover:text-stone-900 hover:bg-[#EFE7DA]/80 transition-colors"
          >
            Explore eligibility
          </a>
          <Link
            className="inline-flex items-center justify-center rounded-full bg-stone-900 px-5 py-2.5 sm:px-6 sm:py-3 text-xs font-bold uppercase tracking-wider text-white hover:bg-emerald-700 active:scale-[0.98] transition-all shadow-xs focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-600/60"
            to="/login"
          >
            Sign in
          </Link>
        </div>
      </motion.nav>

      <main className="max-w-7xl mx-auto px-4 sm:px-6">
        <motion.section
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6 }}
          className="py-12 sm:py-16 md:py-24 grid lg:grid-cols-2 gap-10 lg:gap-12 items-center"
        >
          <div>
            <span className="inline-block px-4 py-2 rounded-full bg-emerald-100 text-emerald-800 text-[10px] uppercase tracking-widest font-bold">
              Placement Prediction &amp; Readiness System
            </span>
            <h1 className="text-4xl sm:text-5xl md:text-7xl font-extrabold tracking-tighter leading-[1.04] mt-6 sm:mt-7">
              Know where you stand.
              <br />
              <span className="text-emerald-600">Before placement season.</span>
            </h1>
            <p className="text-stone-500 text-base sm:text-lg leading-relaxed max-w-xl mt-6 sm:mt-7">
              Understand your campus opportunities, the policies that restrict
              them and the practical steps you can take next.
            </p>
            <div className="flex flex-wrap gap-3 sm:gap-4 mt-8 sm:mt-9">
              <Link
                to="/dashboard"
                className="inline-flex items-center justify-center rounded-full bg-stone-900 px-6 py-3.5 text-xs font-bold uppercase tracking-wider text-white hover:bg-emerald-700 active:scale-[0.98] transition-all shadow-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-600/60"
              >
                Open your dashboard
              </Link>
              <a
                href="#eligibility"
                className="inline-flex items-center justify-center rounded-full border border-stone-300 bg-white/60 hover:bg-white hover:border-stone-900 px-6 py-3.5 text-xs font-bold uppercase tracking-wider text-stone-800 active:scale-[0.98] transition-all"
              >
                Try an eligibility example
              </a>
            </div>
          </div>

          <div className="bg-stone-900 text-white rounded-[32px] sm:rounded-[36px] p-7 sm:p-8 md:p-12 relative shadow-md">
            <span className="text-emerald-400 text-xs uppercase font-bold tracking-widest">
              Every stage tells a different story
            </span>
            <h2 className="text-2xl sm:text-3xl font-extrabold tracking-tight mt-4 sm:mt-5">
              A policy cutoff is not a measure of potential.
            </h2>
            <div className="space-y-4 sm:space-y-5 mt-7 sm:mt-8">
              {[
                "Student profile",
                "Company eligibility",
                "Opportunity lockout",
                "Recruitment stages",
                "Readiness actions",
              ].map((s, i) => (
                <div
                  key={s}
                  className="flex items-center gap-4 border-b border-white/10 pb-3.5 sm:pb-4"
                >
                  <span className="w-8 h-8 rounded-full bg-white/10 grid place-items-center text-emerald-400 text-xs font-mono tabular-nums">
                    0{i + 1}
                  </span>
                  <span className="font-semibold text-sm sm:text-base">{s}</span>
                </div>
              ))}
            </div>
            <p className="text-stone-400 text-sm mt-6 leading-relaxed">
              Student support and placement planning. Every outcome stays
              grounded in available evidence.
            </p>
          </div>
        </motion.section>

        <section className="pb-14 sm:pb-16 grid sm:grid-cols-2 lg:grid-cols-4 gap-5">
          {features.map(([n, title, desc]) => (
            <SpringHoverCard
              key={n}
              className="bg-white p-6 sm:p-7 pb-20 rounded-[28px] border border-stone-200 shadow-2xs"
              actionText="Explore"
              onAction={() =>
                document
                  .getElementById("eligibility")
                  .scrollIntoView({ behavior: "smooth" })
              }
            >
              <span className="text-emerald-700 font-mono tabular-nums text-xs font-bold">
                {n}
              </span>
              <h2 className="font-extrabold text-xl mt-5">{title}</h2>
              <p className="text-sm text-stone-500 leading-relaxed mt-3">
                {desc}
              </p>
            </SpringHoverCard>
          ))}
        </section>

        <section id="eligibility" className="py-10 sm:py-12 grid lg:grid-cols-2 gap-8 items-center">
          <div>
            <span className="text-xs uppercase tracking-widest text-emerald-700 font-bold">
              Interactive example / illustrative criteria
            </span>
            <h2 className="text-3xl sm:text-4xl md:text-5xl tracking-tight font-extrabold mt-4">
              Same student.
              <br />
              Different opportunities.
            </h2>
            <p className="mt-5 text-stone-500 max-w-lg leading-relaxed">
              This example checks CGPA 7.0, zero active backlogs and an optional
              60% board cutoff. It is a policy comparison, not a placement
              prediction.
            </p>
            <p className="mt-5 font-semibold">
              Historical board marks cannot be changed. Company targeting can.
            </p>
          </div>
          <Card title="Explore company policies">
            <TabSelector
              tabs={[
                { id: "board", label: "Board cutoff" },
                { id: "open", label: "No board cutoff" },
              ]}
              activeTab={tab}
              onChange={setTab}
              layoutId="policyExample"
            />
            <div className="space-y-5 mt-6">
              <label className="block text-sm font-medium">
                CGPA:{" "}
                <span className="font-mono tabular-nums font-bold">{cgpa}</span>
                <input
                  className="w-full accent-emerald-600 mt-2 cursor-pointer"
                  aria-label="Example CGPA"
                  type="range"
                  min="0"
                  max="10"
                  step="0.1"
                  value={cgpa}
                  onChange={(e) => setCgpa(Number(e.target.value))}
                />
              </label>
              <div className="rounded-2xl bg-stone-100 p-4 text-sm">
                <p className="font-bold font-mono tabular-nums">
                  Historical 12th marks: {board}%
                </p>
                <p className="mt-1 text-stone-500">
                  Fixed academic history. Compare company policies to find available opportunities.
                </p>
              </div>
              <label className="block text-sm font-medium">
                Active backlogs
                <input
                  className={`${inputClass} mt-2 font-mono tabular-nums`}
                  type="number"
                  min="0"
                  max="100"
                  value={backlogs}
                  onChange={(e) =>
                    setBacklogs(Math.max(0, Number(e.target.value)))
                  }
                />
              </label>
            </div>
            <div
              className={`rounded-2xl p-5 mt-6 ${
                blocked
                  ? "bg-amber-50 text-amber-900 border border-amber-200/80"
                  : "bg-emerald-50 text-emerald-900 border border-emerald-200/80"
              }`}
            >
              <p className="font-extrabold text-xl">
                {blocked
                  ? "Policy restricted"
                  : "Eligible under example criteria"}
              </p>
              <p className="text-sm mt-2">
                {cgpa < 7 ? "CGPA is below 7.0. " : ""}
                {backlogs > 0
                  ? "This policy requires zero active backlogs. "
                  : ""}
                {tab === "board" && board < 60
                  ? "12th marks are below 60%. Explore the company without a board cutoff."
                  : "Technical capability is assessed separately."}
              </p>
            </div>
          </Card>
        </section>

        <motion.section
          initial={{ opacity: 0, y: 16 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.5 }}
          className="py-14 sm:py-16"
        >
          <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
            <div>
              <span className="text-xs uppercase tracking-widest text-emerald-700 font-bold">
                Beyond marks &amp; cutoffs
              </span>
              <h2 className="text-3xl md:text-4xl font-extrabold tracking-tight mt-2">
                Words on true education
              </h2>
            </div>
            <p className="text-xs text-stone-500 font-medium">
              Hover any card to pause
            </p>
          </div>

          <div className="relative overflow-hidden py-2">
            <div className="pointer-events-none absolute inset-y-0 left-0 w-10 sm:w-20 bg-gradient-to-r from-[#FAF6F0] to-transparent z-10" />
            <div className="pointer-events-none absolute inset-y-0 right-0 w-10 sm:w-20 bg-gradient-to-l from-[#FAF6F0] to-transparent z-10" />

            <div className="animate-marquee">
              {[0, 1].map((loopIndex) => (
                <div
                  key={loopIndex}
                  className="flex gap-6 pr-6 shrink-0"
                  aria-hidden={loopIndex === 1}
                >
                  {educationQuotes.map((item, idx) => (
                    <article
                      key={`${loopIndex}-${idx}`}
                      className="w-[290px] sm:w-[360px] shrink-0 bg-white rounded-[28px] p-6 sm:p-7 border border-stone-200 shadow-sm flex flex-col justify-between hover:border-emerald-400 transition-colors"
                    >
                      <div>
                        <div className="flex items-center justify-between gap-2 mb-4">
                          <span className="text-emerald-600 font-serif text-3xl leading-none">
                            &ldquo;
                          </span>
                          <span className="px-2.5 py-0.5 rounded-full bg-emerald-50 text-emerald-800 text-[10px] font-bold uppercase tracking-wider">
                            {item.tag}
                          </span>
                        </div>
                        <p className="text-stone-800 text-base font-medium leading-relaxed">
                          {item.quote}
                        </p>
                      </div>
                      <div className="mt-6 pt-4 border-t border-stone-100 flex items-center justify-between">
                        <span className="text-xs font-extrabold uppercase tracking-wider text-stone-900">
                          — {item.author}
                        </span>
                        <span className="text-[11px] font-mono tabular-nums text-stone-400">
                          0{idx + 1} / 05
                        </span>
                      </div>
                    </article>
                  ))}
                </div>
              ))}
            </div>
          </div>
        </motion.section>
      </main>

      <footer className="border-t border-stone-200 p-8 text-center text-xs uppercase tracking-widest text-stone-500">
        PlaceIQ / Stage-Gated Placement Diagnostics &amp; Opportunity
        Intelligence
      </footer>
    </div>
  );
}
