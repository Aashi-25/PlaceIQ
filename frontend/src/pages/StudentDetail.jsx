import { Link, useParams } from "react-router-dom";
import {
  Card,
  PageTitle,
  Metric,
  EligibilityTable,
  State,
  useResource,
} from "../components/Placement";
export default function StudentDetail() {
  const { id } = useParams();
  const { data, loading, error } = useResource(`/api/students/${id}/diagnosis`);
  return (
    <div className="space-y-8">
      <State loading={loading} error={error} />
      {data && (
        <>
          <PageTitle
            title={data.student.name}
            subtitle={`${data.student.branch || "Branch unavailable"} / Batch ${data.student.batch || "unavailable"}`}
          />
          <Card title="Student profile">
            <div className="grid grid-cols-2 md:grid-cols-4 gap-5">
              {[
                ["CGPA", data.student.cgpa],
                ["10th %", data.student.marks_10],
                ["12th %", data.student.marks_12],
                ["Active backlogs", data.student.active_backlogs],
              ].map(([k, v]) => (
                <div key={k}>
                  <p className="text-xs uppercase text-stone-500">{k}</p>
                  <p className="text-2xl font-bold mt-2">{v ?? "Unknown"}</p>
                </div>
              ))}
            </div>
          </Card>
          <div className="grid md:grid-cols-3 gap-5">
            <Metric
              label="Opportunity lockout"
              value={
                data.eligibility.lockout_index == null
                  ? "Unavailable"
                  : `${data.eligibility.lockout_index}%`
              }
              detail={
                data.eligibility.is_complete
                  ? "Based on configured company-role opportunities"
                  : "Partial result: some criteria need verification"
              }
            />
            <Metric
              label="Eligible opportunities"
              value={`${data.eligibility.eligible_companies} / ${data.eligibility.total_companies}`}
            />
            <Metric
              label="Blocked opportunities"
              value={data.eligibility.blocked_companies}
              detail={`${data.eligibility.unknown_companies} unknown`}
            />
          </div>
          <p className="rounded-2xl bg-amber-50 border border-amber-200 p-5 text-amber-900">
            {data.message}
          </p>
          <Card title="Company eligibility">
            <EligibilityTable companies={data.companies} />
          </Card>
          <Card title="Recruitment history">
            {data.funnel.history.length ? (
              <div className="space-y-4">
                {data.funnel.history.map((r) => (
                  <div
                    key={r.id}
                    className="flex flex-wrap gap-3 justify-between border-b pb-4"
                  >
                    <div>
                      <strong>
                        {r.company_name} / {r.role_name}
                      </strong>
                      <p className="text-sm text-stone-500">
                        {r.visit_date} / Round {r.round_order}: {r.round_name}
                      </p>
                    </div>
                    <span className="text-sm font-bold">
                      {r.status.replaceAll("_", " ")}
                    </span>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-stone-500">
                No recruitment round history has been imported for this student.
              </p>
            )}
          </Card>
          <div className="grid md:grid-cols-2 gap-6">
            <Card title="OA clearance readiness">
              <p className="text-stone-500">
                {data.funnel.oa_readiness.message}
              </p>
            </Card>
            <Card title="Technical capability">
              <p className="text-stone-500">
                Technical capability has not yet been assessed. Academic policy
                restrictions do not establish technical strength or weakness.
              </p>
            </Card>
            <Card title="Service / product readiness">
              <p className="text-stone-500">
                Both track views will become available when skill indicators and
                stage models are supported.
              </p>
            </Card>
            <Card title="Explanation">
              <p className="text-stone-500">
                {data.explanation_status} Exact restrictions are listed in the
                company table above.
              </p>
            </Card>
          </div>
          <Card title="Recommended actions">
            {data.recommendations.length ? (
              data.recommendations.map((a) => (
                <div key={a.factor} className="border-b border-stone-100 py-4">
                  <span className="text-xs uppercase text-emerald-700 font-bold">
                    {a.priority} priority
                  </span>
                  <p className="mt-2">{a.message}</p>
                </div>
              ))
            ) : (
              <p className="text-stone-500">
                No policy-specific actions identified from available data.
              </p>
            )}
            <Link
              className="inline-block mt-5 text-emerald-700 font-bold"
              to="/interventions"
            >
              View readiness action plans
            </Link>
          </Card>
        </>
      )}
    </div>
  );
}
