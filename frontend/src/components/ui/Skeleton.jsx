export function Skeleton({ className = "h-4 w-full rounded-lg" }) {
  return <div className={`skeleton-shimmer ${className}`} aria-hidden="true" />;
}

export function MetricSkeleton() {
  return (
    <div className="rounded-2xl bg-[#FFFDF9] border border-[#E7DFD3] p-5 space-y-3">
      <Skeleton className="h-3 w-24 rounded-md" />
      <Skeleton className="h-8 w-20 rounded-lg" />
      <Skeleton className="h-3 w-36 rounded-md" />
    </div>
  );
}

export function CardSkeleton({ rows = 3 }) {
  return (
    <div className="rounded-2xl bg-[#FFFDF9] border border-[#E7DFD3] p-5 sm:p-6 space-y-4">
      <div className="flex items-center justify-between gap-4">
        <Skeleton className="h-5 w-44 rounded-lg" />
        <Skeleton className="h-6 w-20 rounded-full" />
      </div>
      <div className="space-y-2.5">
        {Array.from({ length: rows }).map((_, i) => (
          <Skeleton
            key={i}
            className={`h-4 rounded-md ${i === rows - 1 ? "w-2/3" : "w-full"}`}
          />
        ))}
      </div>
    </div>
  );
}

export function TableSkeleton({ rows = 5 }) {
  return (
    <div className="rounded-2xl bg-[#FFFDF9] border border-[#E7DFD3] overflow-hidden">
      <div className="p-4 border-b border-[#EFE7DA] flex gap-4">
        <Skeleton className="h-3.5 w-32 rounded-md" />
        <Skeleton className="h-3.5 w-24 rounded-md" />
        <Skeleton className="h-3.5 w-20 rounded-md ml-auto" />
      </div>
      <div className="divide-y divide-[#EFE7DA]">
        {Array.from({ length: rows }).map((_, i) => (
          <div key={i} className="p-4 flex items-center justify-between gap-4">
            <Skeleton className="h-4 w-48 rounded-md" />
            <Skeleton className="h-4 w-24 rounded-md" />
            <Skeleton className="h-5 w-20 rounded-full" />
          </div>
        ))}
      </div>
    </div>
  );
}

export default Skeleton;
