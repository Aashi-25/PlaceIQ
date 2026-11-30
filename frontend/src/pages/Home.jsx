import { useState } from "react";
import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import { Card, inputClass } from "../components/Placement";
import { Badge, Button } from "../components/ui";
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
        className="max-w-7xl mx-auto px-6 py-6 flex items-center justify-between"
      >
        <Link
          to="/"
          className="font-bold tracking-tight flex items-center gap-2.5"
        >
          <span className="rounded-xl bg-[#1B4332] text-[#FAF6F0] w-9 h-9 grid place-items-center text-sm font-bold">
            P
          </span>
          <span className="text-base">PlaceIQ</span>
        </Link>
        <div className="flex items-center gap-3">
          <a href="#eligibility" className="hidden sm:block">
            <Button variant="ghost" size="sm">
              Explore eligibility
            </Button>
          </a>
          <Link to="/login">
            <Button variant="primary" size="md">
              Sign in
            </Button>
          </Link>
        </div>
      </motion.nav>

      <main className="max-w-7xl mx-auto px-6">
        <motion.section
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6 }}
          className="py-14 md:py-20 grid lg:grid-cols-2 gap-12 items-center"
        >
          <div>
            <Badge variant="verified" dot size="md">
              Placement Prediction &amp; Readiness System
            </Badge>
            <h1 className="text-4xl sm:text-5xl md:text-7xl font-bold tracking-tight leading-[1.04] mt-6 text-stone-900">
              Know where you stand.
              <br />
              <span className="text-[#1B4332]">Before placement season.</span>
            </h1>
            <p className="text-stone-600 text-base sm:text-lg leading-relaxed max-w-xl mt-6">
              Understand your campus opportunities, the policies that restrict
              them, and the practical steps you can take next.
            </p>
            <div className="flex flex-wrap gap-3 mt-8">
              <Link to="/dashboard">
                <Button variant="primary" size="lg">
                  Open your dashboard
                </Button>
              </Link>
              <a href="#eligibility">
                <Button variant="secondary" size="lg">
                  Try an eligibility example
                </Button>
              </a>
            </div>
          </div>

          <div className="bg-[#1B4332] text-[#FAF6F0] rounded-3xl p-8 md:p-11 relative shadow-lg">
            <span className="text-emerald-300 text-xs uppercase font-semibold tracking-widest">
              Every stage tells a different story
            </span>
            <h2 className="text-2xl sm:text-3xl font-bold tracking-tight mt-4">
              A policy cutoff is not a measure of potential.
            </h2>
            <div className="space-y-4 mt-7">
              {[
                "Student profile",
                "Company eligibility",
                "Opportunity lockout",
                "Recruitment stages",
                "Readiness actions",
              ].map((s, i) => (
                <div
                  key={s}
                  className="flex items-center gap-4 border-b border-white/15 pb-3.5"
                >
                  <span className="w-8 h-8 rounded-xl bg-white/10 grid place-items-center text-emerald-300 text-xs font-mono tabular-nums">
                    0{i + 1}
                  </span>
                  <span className="font-medium">{s}</span>
                </div>
              ))}
            </div>
            <p className="text-emerald-100/75 text-sm mt-6 leading-relaxed">
              Student support and placement planning. Every outcome stays
              grounded in available institutional and technical evidence.
            </p>
          </div>
        </motion.section>

        <section className="pb-14 grid sm:grid-cols-2 lg:grid-cols-4 gap-5">
          {features.map(([n, title, desc]) => (
            <SpringHoverCard
              key={n}
              className="bg-[#FFFDF9] p-6 pb-20 rounded-2xl border border-[#E7DFD3] shadow-[0_1px_2px_rgba(28,25,23,0.04)]"
              actionText="Explore"
              fabColor="bg-[#1B4332] text-[#FAF6F0]"
              onAction={() =>
                document
                  .getElementById("eligibility")
                  .scrollIntoView({ behavior: "smooth" })
              }
            >
              <span className="text-[#1B4332] font-mono tabular-nums text-xs font-semibold">
                {n}
              </span>
              <h2 className="font-bold text-lg text-stone-900 mt-4 tracking-tight">
                {title}
              </h2>
              <p className="text-sm text-stone-500 leading-relaxed mt-2.5">
                {desc}
              </p>
            </SpringHoverCard>
          ))}
        </section>

        <section id="eligibility" className="py-12 grid lg:grid-cols-2 gap-8 items-center">
          <div>
            <span className="text-xs uppercase tracking-widest text-[#1B4332] font-semibold">
              Interactive example / illustrative criteria
            </span>
            <h2 className="text-3xl sm:text-4xl md:text-5xl tracking-tight font-bold mt-3 text-stone-900">
              Same student.
              <br />
              Different opportunities.
            </h2>
            <p className="mt-4 text-stone-600 max-w-lg leading-relaxed">
              This example checks CGPA 7.0, zero active backlogs and an optional
              60% board cutoff. It is a deterministic policy comparison, not a
              placement guarantee.
            </p>
            <p className="mt-4 font-semibold text-stone-800">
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
              activeColor="bg-[#1B4332] text-[#FAF6F0]"
            />
            <div className="space-y-4 mt-5">
              <label className="block text-sm font-medium text-stone-700">
                CGPA:{" "}
                <span className="font-mono tabular-nums font-bold text-[#1B4332]">
                  {cgpa}
                </span>
                <input
                  className="w-full accent-[#1B4332] mt-2"
                  aria-label="Example CGPA"
                  type="range"
                  min="0"
                  max="10"
                  step="0.1"
                  value={cgpa}
                  onChange={(e) => setCgpa(Number(e.target.value))}
                />
              </label>
              <div className="rounded-xl bg-[#FAF6F0] border border-[#E7DFD3] p-4 text-sm">
                <p className="font-semibold text-stone-900">
                  Historical 12th marks:{" "}
                  <span className="font-mono tabular-nums">{board}%</span>
                </p>
                <p className="mt-1 text-xs text-stone-500">
                  Fixed academic history. Compare company policies to find open drives.
                </p>
              </div>
              <label className="block text-sm font-medium text-stone-700">
                Active backlogs
                <input
                  className={`${inputClass} mt-1.5 font-mono tabular-nums`}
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
              className={`rounded-xl p-4 mt-5 border ${
                blocked
                  ? "bg-amber-50 border-amber-200 text-amber-900"
                  : "bg-[#E7F0EA] border-[#BBD4C3] text-[#143325]"
              }`}
            >
              <p className="font-bold text-base sm:text-lg">
                {blocked
                  ? "Policy restricted"
                  : "Eligible under example criteria"}
              </p>
              <p className="text-xs sm:text-sm mt-1.5 leading-relaxed">
                {cgpa < 7 ? "CGPA is below 7.0. " : ""}
                {backlogs > 0
                  ? "This policy requires zero active backlogs. "
                  : ""}
                {tab === "board" && board < 60
                  ? "12th marks are below 60%. Explore companies without a board cutoff."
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
          className="py-16"
        >
          <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
            <div>
              <span className="text-xs uppercase tracking-widest text-[#1B4332] font-semibold">
                Beyond marks &amp; cutoffs
              </span>
              <h2 className="text-3xl md:text-4xl font-bold tracking-tight mt-2 text-stone-900">
                Words on true education
              </h2>
            </div>
            <p className="text-xs text-stone-500 font-medium">
              Hover any card to pause
            </p>
          </div>

          <div className="relative overflow-hidden py-2">
            <div className="pointer-events-none absolute inset-y-0 left-0 w-12 sm:w-20 bg-gradient-to-r from-[#FAF6F0] to-transparent z-10" />
            <div className="pointer-events-none absolute inset-y-0 right-0 w-12 sm:w-20 bg-gradient-to-l from-[#FAF6F0] to-transparent z-10" />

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
                      className="w-[300px] sm:w-[360px] shrink-0 bg-[#FFFDF9] rounded-2xl p-6 sm:p-7 border border-[#E7DFD3] shadow-[0_1px_2px_rgba(28,25,23,0.04)] flex flex-col justify-between hover:border-[#1B4332]/40 transition-colors"
                    >
                      <div>
                        <div className="flex items-center justify-between gap-2 mb-4">
                          <span className="text-[#1B4332] font-serif text-3xl leading-none">
                            &ldquo;
                          </span>
                          <Badge variant="verified" size="sm">
                            {item.tag}
                          </Badge>
                        </div>
                        <p className="text-stone-800 text-base font-medium leading-relaxed">
                          {item.quote}
                        </p>
                      </div>
                      <div className="mt-6 pt-4 border-t border-[#EFE7DA] flex items-center justify-between">
                        <span className="text-xs font-semibold uppercase tracking-wider text-stone-900">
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

      <footer className="border-t border-[#E7DFD3] p-8 text-center text-xs uppercase tracking-widest text-stone-500">
        PlaceIQ / Stage-Gated Placement Diagnostics &amp; Opportunity
        Intelligence
      </footer>
    </div>
  );
}
