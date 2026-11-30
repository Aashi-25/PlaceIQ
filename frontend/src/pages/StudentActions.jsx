import { Link } from "react-router-dom";
import { Card, PageTitle, State, useResource } from "../components/Placement";
import { Badge, Button, EmptyState } from "../components/ui";

export default function StudentActions() {
  const { data, loading, error } = useResource("/api/student/actions");

  const recommendations = data?.recommendations || [];
  const actions = data?.actions || [];

  return (
    <div className="space-y-6 sm:space-y-8">
      <PageTitle
        title="Your Action Plan"
        eyebrow="Next Steps & T&P Support"
        subtitle="Simple, prioritized steps based on your eligibility checks, test scores, and coordinator reviews."
        action={
          <Link to="/student/profile">
            <Button variant="secondary" size="sm">
              Update Coding Profile →
            </Button>
          </Link>
        }
      />

      <State loading={loading} error={error} />

      {data && (
        <div className="grid lg:grid-cols-2 gap-6 items-start">
          <Card
            title="Policy & Skill Remediation Priorities"
            subtitle="Automated actions derived from company eligibility locks and assessment evidence."
            action={
              <Badge variant="neutral" size="sm" className="font-mono tabular-nums">
                {recommendations.length} items
              </Badge>
            }
          >
            {recommendations.length ? (
              <div className="space-y-3">
                {recommendations.map((a, idx) => {
                  const isHigh = String(a.priority).toUpperCase() === "HIGH";
                  return (
                    <div
                      key={a.factor || idx}
                      className="rounded-xl border border-[#E7DFD3] bg-[#FAF6F0] p-4 space-y-2"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-xs font-semibold text-stone-900 capitalize">
                          {a.factor ? a.factor.replaceAll("_", " ") : `Recommendation #${idx + 1}`}
                        </span>
                        <Badge variant={isHigh ? "blocked" : "warning"} dot size="sm">
                          {a.priority || "MEDIUM"} Priority
                        </Badge>
                      </div>
                      <p className="text-xs sm:text-sm text-stone-700 leading-relaxed">
                        {a.message}
                      </p>
                    </div>
                  );
                })}
              </div>
            ) : (
              <EmptyState
                title="No immediate policy restrictions"
                description="Your current record meets policy baselines. Focus on OA readiness and verified project depth."
              />
            )}
          </Card>

          <Card
            title="TPC Assigned Action Plans"
            subtitle="Scheduled mentoring sessions, remediation tracks, and follow-ups from Training & Placement staff."
            action={
              <Badge variant="verified" size="sm" className="font-mono tabular-nums">
                {actions.length} assigned
              </Badge>
            }
          >
            {actions.length ? (
              <div className="space-y-3">
                {actions.map((a) => (
                  <div
                    key={a.id}
                    className="rounded-xl border border-[#E7DFD3] bg-[#FAF6F0] p-4 space-y-2"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <strong className="text-sm font-semibold text-stone-900">
                        {a.type.replaceAll("_", " ")}
                      </strong>
                      <div className="flex items-center gap-2">
                        <Badge
                          variant={a.status === "COMPLETED" ? "verified" : "warning"}
                          size="sm"
                        >
                          {a.status}
                        </Badge>
                      </div>
                    </div>
                    <p className="text-[11px] font-mono tabular-nums text-stone-500">
                      Scheduled: {a.scheduled_date || "Date pending"}
                    </p>
                    <p className="text-xs sm:text-sm text-stone-700 leading-relaxed">
                      {a.description}
                    </p>
                  </div>
                ))}
              </div>
            ) : (
              <EmptyState
                title="No TPC action plans scheduled"
                description="When coordinators assign targeted remediation workshops or mock interviews, they will appear here."
              />
            )}
          </Card>
        </div>
      )}
    </div>
  );
}
