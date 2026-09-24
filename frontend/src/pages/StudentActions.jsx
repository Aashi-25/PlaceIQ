import { Link } from "react-router-dom";
import { Card, PageTitle, State, useResource } from "../components/Placement";

export default function StudentActions() {
  const { data, loading, error } = useResource("/api/student/actions");

  return (
    <div className="space-y-8">
      <PageTitle
        title="My action plan"
        subtitle="Practical next steps based on your current evidence, eligibility, and readiness indicators."
      />
      <State loading={loading} error={error} />
      {data && (
        <Card>
          {data.length > 0 ? (
            <div className="space-y-1">
              {data.map((a, i) => (
                <div key={a.factor || i} className="border-b border-stone-100 py-4">
                  <div className="flex items-center gap-3 mb-1">
                    <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wider ${
                      a.priority === "HIGH"
                        ? "bg-rose-100 text-rose-700"
                        : a.priority === "MEDIUM"
                          ? "bg-amber-100 text-amber-700"
                          : "bg-stone-100 text-stone-600"
                    }`}>
                      {a.priority} priority
                    </span>
                    <span className="text-[10px] font-bold uppercase tracking-wider text-stone-400">
                      {(a.factor || "").replaceAll("_", " ")}
                    </span>
                  </div>
                  <p className="text-sm">{a.message}</p>
                  {a.additional_companies > 0 && (
                    <p className="text-xs text-emerald-700 font-bold mt-1">
                      Could unlock {a.additional_companies} additional opportunities
                    </p>
                  )}
                </div>
              ))}
            </div>
          ) : (
            <p className="text-stone-500">No evidence-specific actions available yet. Connect your coding profiles and add projects to receive personalized recommendations.</p>
          )}
          <div className="flex gap-4 mt-5">
            <Link className="text-emerald-700 font-bold text-sm hover:text-emerald-900 transition-colors" to="/student/profile">
              Update skill profile →
            </Link>
            <Link className="text-emerald-700 font-bold text-sm hover:text-emerald-900 transition-colors" to="/student/eligibility">
              View company eligibility →
            </Link>
          </div>
        </Card>
      )}
    </div>
  );
}
