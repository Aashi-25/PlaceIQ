import {
  Card,
  PageTitle,
  EligibilityTable,
  State,
  useResource,
} from "../components/Placement";
export default function Companies() {
  const { data, loading, error } = useResource("/api/companies");
  return (
    <div className="space-y-8">
      <PageTitle
        title="Company opportunities"
        subtitle="Explore hiring tracks and campus eligibility requirements. Your student diagnosis shows your individual eligibility."
      />
      <State loading={loading} error={error} />
      {data && (
        <Card title="Company criteria">
          <EligibilityTable companies={data} />
        </Card>
      )}
    </div>
  );
}
