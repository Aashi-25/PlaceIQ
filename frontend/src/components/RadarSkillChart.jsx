/**
 * RadarSkillChart.jsx — Hope Rise Editorial Radar / Spider Skill Web Chart
 *
 * Visualizes student multidimensional skill readiness across 6 placement axes:
 * 1. Competitive Coding (LeetCode, Codeforces, CodeChef)
 * 2. Core CS (DSA, DBMS, OS, Networks, OOP)
 * 3. Project Depth (Full-stack complexity, deployed live URLs)
 * 4. Git & Repos (Engineering practice, language diversity, stars)
 * 5. OA & Aptitude (Recruitment round history & reasoning)
 * 6. Academics (CGPA & eligibility benchmark)
 */
import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";

export default function RadarSkillChart({
  skills = [],
  title = "Skill Readiness Radar",
  subtitle = "Multidimensional competence polygon mapping technical, algorithmic, and academic signals.",
}) {
  const [hoveredAxis, setHoveredAxis] = useState(null);

  // Default axes if skills array is empty
  const defaultAxes = [
    { axis: "Competitive Coding", score: 0, fullMark: 100, source: "LeetCode / Codeforces / CodeChef" },
    { axis: "Core CS", score: 0, fullMark: 100, source: "DSA, DBMS, OS, Networks, OOP" },
    { axis: "Project Depth", score: 0, fullMark: 100, source: "Full-stack apps & deployments" },
    { axis: "Git & Repos", score: 0, fullMark: 100, source: "GitHub activity & diversity" },
    { axis: "OA & Aptitude", score: 0, fullMark: 100, source: "Recruitment OA clearance rate" },
    { axis: "Academics", score: 0, fullMark: 100, source: "CGPA & institutional marks" },
  ];

  const axes = skills.length >= 3 ? skills : defaultAxes;
  const numAxes = axes.length;

  // Geometry configuration
  const size = 420;
  const cx = size / 2;
  const cy = size / 2;
  const maxR = 130;
  const gridLevels = [0.2, 0.4, 0.6, 0.8, 1.0];

  // Helper to compute (x, y) for a given axis index and normalized value (0.0 to 1.0)
  const getPoint = (index, value = 1.0) => {
    // Start from top (-PI/2) and rotate clockwise
    const angle = -Math.PI / 2 + (index * 2 * Math.PI) / numAxes;
    const r = maxR * Math.max(0.05, Math.min(1.0, value));
    return {
      x: cx + r * Math.cos(angle),
      y: cy + r * Math.sin(angle),
      angle,
    };
  };

  // Label coordinates (positioned slightly beyond 100% radius)
  const getLabelPoint = (index) => {
    const angle = -Math.PI / 2 + (index * 2 * Math.PI) / numAxes;
    const r = maxR + 32;
    return {
      x: cx + r * Math.cos(angle),
      y: cy + r * Math.sin(angle),
      angle,
    };
  };

  // Generate SVG polygon points string for a given level
  const getGridPolygonPoints = (level) => {
    return Array.from({ length: numAxes })
      .map((_, i) => {
        const { x, y } = getPoint(i, level);
        return `${x.toFixed(1)},${y.toFixed(1)}`;
      })
      .join(" ");
  };

  // Student skill data polygon points
  const dataPolygonPoints = axes
    .map((axis, i) => {
      const normalized = (axis.score || 0) / (axis.fullMark || 100);
      const { x, y } = getPoint(i, normalized);
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");

  // Summary computations
  const scores = axes.map((a) => a.score || 0);
  const avgScore = Math.round(scores.reduce((a, b) => a + b, 0) / (scores.length || 1));
  const topSkill = [...axes].sort((a, b) => (b.score || 0) - (a.score || 0))[0];
  const growthArea = [...axes].sort((a, b) => (a.score || 0) - (b.score || 0))[0];

  return (
    <div className="bg-white rounded-3xl p-6 sm:p-8 border border-stone-200 shadow-xs space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-stone-100 pb-5">
        <div>
          <div className="flex items-center gap-2.5">
            <span className="w-2.5 h-2.5 rounded-full bg-emerald-500 animate-pulse" />
            <h3 className="font-extrabold text-base sm:text-lg text-stone-900 tracking-tight">
              {title}
            </h3>
            <span className="px-2.5 py-0.5 rounded-full bg-emerald-50 text-emerald-800 text-[10px] font-bold uppercase tracking-wider border border-emerald-200/60">
              Interactive Web
            </span>
          </div>
          <p className="text-xs text-stone-500 mt-1 max-w-xl">{subtitle}</p>
        </div>

        {/* Global Average Pill */}
        <div className="flex items-center gap-3 bg-[#FAF6F0] px-4 py-2 rounded-2xl border border-stone-200/80 self-start sm:self-auto">
          <div>
            <p className="text-[10px] font-extrabold uppercase tracking-wider text-stone-400">
              Readiness Balance
            </p>
            <p className="text-lg font-mono font-black text-stone-900 leading-tight">
              {avgScore}
              <span className="text-xs text-stone-400 font-normal"> / 100</span>
            </p>
          </div>
        </div>
      </div>

      {/* Main Radar SVG + Interactive Details */}
      <div className="grid lg:grid-cols-12 gap-8 items-center">
        {/* SVG Spider Chart */}
        <div className="lg:col-span-7 flex justify-center relative select-none">
          <svg
            viewBox={`0 0 ${size} ${size}`}
            className="w-full max-w-[400px] h-auto overflow-visible"
          >
            <defs>
              {/* Radial gradient fill for the polygon */}
              <radialGradient id="spiderWebGradient" cx="50%" cy="50%" r="50%">
                <stop offset="0%" stopColor="#10B981" stopOpacity="0.45" />
                <stop offset="70%" stopColor="#10B981" stopOpacity="0.22" />
                <stop offset="100%" stopColor="#059669" stopOpacity="0.10" />
              </radialGradient>
              {/* Subtle drop shadow for vertices */}
              <filter id="nodeGlow" x="-50%" y="-50%" width="200%" height="200%">
                <feDropShadow dx="0" dy="1" stdDeviation="2" floodColor="#059669" floodOpacity="0.3" />
              </filter>
            </defs>

            {/* 1. Concentric Web Polygons */}
            {gridLevels.map((level, idx) => (
              <polygon
                key={level}
                points={getGridPolygonPoints(level)}
                fill="none"
                stroke="#E7E5E4"
                strokeWidth={idx === gridLevels.length - 1 ? "1.5" : "1"}
                strokeDasharray={idx === gridLevels.length - 1 ? undefined : "3 3"}
              />
            ))}

            {/* Level percentage markers along the top axis */}
            {gridLevels.map((level) => {
              const pt = getPoint(0, level);
              return (
                <text
                  key={level}
                  x={pt.x + 6}
                  y={pt.y + 3}
                  fontSize="9"
                  fontFamily="monospace"
                  fontWeight="600"
                  fill="#A8A29E"
                >
                  {Math.round(level * 100)}%
                </text>
              );
            })}

            {/* 2. Radiating Spokes from Center to 100% Perimeter */}
            {axes.map((_, i) => {
              const outer = getPoint(i, 1.0);
              const isHovered = hoveredAxis === i;
              return (
                <line
                  key={i}
                  x1={cx}
                  y1={cy}
                  x2={outer.x}
                  y2={outer.y}
                  stroke={isHovered ? "#10B981" : "#E7E5E4"}
                  strokeWidth={isHovered ? "2" : "1"}
                  className="transition-colors duration-200"
                />
              );
            })}

            {/* 3. Student Data Polygon with Smooth Framer Motion */}
            <motion.polygon
              initial={{ scale: 0, opacity: 0, originX: `${cx}px`, originY: `${cy}px` }}
              animate={{ scale: 1, opacity: 1 }}
              transition={{ duration: 0.6, ease: "easeOut" }}
              points={dataPolygonPoints}
              fill="url(#spiderWebGradient)"
              stroke="#059669"
              strokeWidth="2.5"
              strokeLinejoin="round"
            />

            {/* 4. Interactive Vertex Nodes & Hover Circles */}
            {axes.map((axis, i) => {
              const normalized = (axis.score || 0) / (axis.fullMark || 100);
              const pt = getPoint(i, normalized);
              const isHovered = hoveredAxis === i;

              return (
                <g
                  key={axis.axis}
                  className="cursor-pointer"
                  onMouseEnter={() => setHoveredAxis(i)}
                  onMouseLeave={() => setHoveredAxis(null)}
                >
                  {/* Outer pulse when hovered */}
                  {isHovered && (
                    <circle
                      cx={pt.x}
                      cy={pt.y}
                      r="12"
                      fill="#10B981"
                      fillOpacity="0.25"
                      className="animate-ping"
                    />
                  )}
                  {/* Visible node circle */}
                  <circle
                    cx={pt.x}
                    cy={pt.y}
                    r={isHovered ? "6" : "4.5"}
                    fill="#FFFFFF"
                    stroke={isHovered ? "#047857" : "#10B981"}
                    strokeWidth={isHovered ? "3" : "2"}
                    filter="url(#nodeGlow)"
                    className="transition-all duration-150"
                  />
                </g>
              );
            })}

            {/* 5. Axis Labels around the Perimeter */}
            {axes.map((axis, i) => {
              const pos = getLabelPoint(i);
              const isHovered = hoveredAxis === i;

              // Text anchor calculation based on angle
              let textAnchor = "middle";
              let dy = "0.35em";
              if (Math.abs(pos.x - cx) > 15) {
                textAnchor = pos.x > cx ? "start" : "end";
              } else {
                dy = pos.y > cy ? "1em" : "-0.5em";
              }

              return (
                <g
                  key={axis.axis}
                  className="cursor-pointer select-none"
                  onMouseEnter={() => setHoveredAxis(i)}
                  onMouseLeave={() => setHoveredAxis(null)}
                >
                  <text
                    x={pos.x}
                    y={pos.y}
                    textAnchor={textAnchor}
                    dy={dy}
                    className={`text-[11px] font-bold tracking-tight transition-colors ${
                      isHovered ? "fill-emerald-800 font-extrabold" : "fill-stone-700"
                    }`}
                  >
                    {axis.axis}
                  </text>
                  <text
                    x={pos.x}
                    y={pos.y + 13}
                    textAnchor={textAnchor}
                    dy={dy}
                    className="text-[10px] font-mono font-bold fill-emerald-600"
                  >
                    {Math.round(axis.score || 0)}/100
                  </text>
                </g>
              );
            })}
          </svg>
        </div>

        {/* Diagnostic Panel & Axis Explorer */}
        <div className="lg:col-span-5 space-y-4">
          {/* Active Highlight or Summary Card */}
          <div className="bg-[#FAF6F0] p-5 rounded-2xl border border-stone-200/90 relative overflow-hidden">
            <AnimatePresence mode="wait">
              {hoveredAxis !== null ? (
                <motion.div
                  key={hoveredAxis}
                  initial={{ opacity: 0, y: 6 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -6 }}
                  transition={{ duration: 0.15 }}
                  className="space-y-2"
                >
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] font-extrabold uppercase tracking-widest text-emerald-800 bg-emerald-100 px-2 py-0.5 rounded-full">
                      Inspecting Vector
                    </span>
                    <span className="font-mono text-xs font-bold text-stone-500">
                      Rank: #{hoveredAxis + 1}
                    </span>
                  </div>
                  <h4 className="text-base font-extrabold text-stone-900">
                    {axes[hoveredAxis].axis}
                  </h4>
                  <div className="flex items-baseline gap-2">
                    <span className="text-3xl font-black font-mono text-emerald-600">
                      {Math.round(axes[hoveredAxis].score || 0)}
                    </span>
                    <span className="text-xs font-bold text-stone-400 uppercase">
                      / 100 benchmark
                    </span>
                  </div>
                  <p className="text-xs text-stone-600 leading-relaxed">
                    {axes[hoveredAxis].source || "Evidence derived from student records."}
                  </p>
                </motion.div>
              ) : (
                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] font-extrabold uppercase tracking-widest text-stone-500 bg-stone-200/60 px-2 py-0.5 rounded-full">
                      Radar Summary
                    </span>
                    <span className="text-[10px] text-stone-400 font-bold uppercase">
                      Hover to inspect
                    </span>
                  </div>
                  <h4 className="text-base font-extrabold text-stone-900">
                    Multidimensional Symmetry
                  </h4>
                  <p className="text-xs text-stone-600 leading-relaxed">
                    Hover over any vertex or label on the spider web to view individual evidence sources,
                    weighting signals, and score contributions.
                  </p>
                </div>
              )}
            </AnimatePresence>
          </div>

          {/* Quick Stat Pill Grid */}
          <div className="grid grid-cols-2 gap-3">
            <div className="p-3.5 rounded-2xl bg-white border border-stone-200 shadow-2xs">
              <p className="text-[10px] font-extrabold uppercase tracking-wider text-emerald-700">
                ★ Top Strength
              </p>
              <p className="text-xs font-bold text-stone-900 mt-1 truncate">
                {topSkill?.axis || "—"}
              </p>
              <p className="text-xs font-mono font-black text-emerald-600 mt-0.5">
                {Math.round(topSkill?.score || 0)}/100
              </p>
            </div>

            <div className="p-3.5 rounded-2xl bg-white border border-stone-200 shadow-2xs">
              <p className="text-[10px] font-extrabold uppercase tracking-wider text-amber-700">
                ▲ Growth Opportunity
              </p>
              <p className="text-xs font-bold text-stone-900 mt-1 truncate">
                {growthArea?.axis || "—"}
              </p>
              <p className="text-xs font-mono font-black text-amber-600 mt-0.5">
                {Math.round(growthArea?.score || 0)}/100
              </p>
            </div>
          </div>

          {/* Mini Axis List */}
          <div className="space-y-1.5 pt-1">
            {axes.map((a, i) => (
              <button
                key={a.axis}
                onClick={() => setHoveredAxis(hoveredAxis === i ? null : i)}
                onMouseEnter={() => setHoveredAxis(i)}
                onMouseLeave={() => setHoveredAxis(null)}
                className={`w-full flex items-center justify-between px-3 py-2 rounded-xl text-left transition-all ${
                  hoveredAxis === i
                    ? "bg-emerald-50 border border-emerald-200 text-emerald-900"
                    : "hover:bg-stone-50 border border-transparent text-stone-700"
                }`}
              >
                <div className="flex items-center gap-2">
                  <span
                    className={`w-2 h-2 rounded-full ${
                      (a.score || 0) >= 70
                        ? "bg-emerald-500"
                        : (a.score || 0) >= 40
                        ? "bg-amber-500"
                        : "bg-rose-400"
                    }`}
                  />
                  <span className="text-xs font-bold">{a.axis}</span>
                </div>
                <div className="flex items-center gap-3">
                  <div className="w-16 bg-stone-100 rounded-full h-1.5 overflow-hidden">
                    <div
                      className="bg-emerald-500 h-full rounded-full transition-all duration-300"
                      style={{ width: `${Math.min(100, a.score || 0)}%` }}
                    />
                  </div>
                  <span className="text-xs font-mono font-bold w-7 text-right">
                    {Math.round(a.score || 0)}
                  </span>
                </div>
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
