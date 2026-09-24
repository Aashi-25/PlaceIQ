import { useState } from "react";
import { Card, PageTitle, EligibilityTable, State, useResource, inputClass } from "../components/Placement";
export default function StudentEligibility() {
 const {data, loading, error} = useResource("/api/student/eligibility");
 const [filter, setFilter] = useState("All");
 const companies = data?.companies.filter(c => filter === "All" || (filter === "Eligible" ? c.status === "ELIGIBLE" : filter === "Restricted" ? c.status === "BLOCKED" : c.company_track === filter.toUpperCase())) || [];
 return <div className="space-y-8"><PageTitle title="My company eligibility" subtitle="Official policy comparisons for your linked student record."/><State loading={loading} error={error}/>{data && <Card><label>Filter opportunities<select className={`${inputClass} my-4`} value={filter} onChange={e=>setFilter(e.target.value)}>{["All","Eligible","Restricted","Service","Product"].map(x=><option key={x}>{x}</option>)}</select></label><EligibilityTable companies={companies}/></Card>}</div>;
}
