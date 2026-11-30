export function Skeleton({ className = "h-4 w-full rounded-lg" }) {
  return <div className={`skeleton-shimmer ${className}`} aria-hidden="true" />;
}

export function MetricSkeleton() {
  return (
    <div className="rounded-[28px] bg-white border border-stone-200/90 border-b-2 border-b-stone-300/80 shadow-[0_6px_20px_-6px_rgba(28,25,23,0.08)] p-5 space-y-3">
      <Skeleton className="h-3 w-24 rounded-md" />
      <Skeleton className="h-8 w-20 rounded-lg" />
      <Skeleton className="h-3 w-36 rounded-md" />
    </div>
  );
}

export function CardSkeleton({ rows = 3 }) {
  return (
    <div className="rounded-[28px] bg-white border border-stone-200/90 border-b-2 border-b-stone-300/80 shadow-[0_6px_20px_-6px_rgba(28,25,23,0.08)] p-5 sm:p-7 space-y-4">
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
    <div className="rounded-[28px] bg-white border border-stone-200/90 border-b-2 border-b-stone-300/80 shadow-[0_6px_20px_-6px_rgba(28,25,23,0.08)] overflow-hidden">
      <div className="p-4 border-b border-stone-100 flex gap-4">
        <Skeleton className="h-3.5 w-32 rounded-md" />
        <Skeleton className="h-3.5 w-24 rounded-md" />
        <Skeleton className="h-3.5 w-20 rounded-md ml-auto" />
      </div>
      <div className="divide-y divide-stone-100">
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

export function AppShellSkeleton() {
  return (
    <div className="min-h-screen bg-[#FAF6F0] flex flex-col" aria-label="Loading">
      {/* Sticky Navbar Skeleton */}
      <div className="h-16 bg-[#FAF6F0]/90 border-b border-stone-200/80 px-4 sm:px-6 lg:px-8 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <Skeleton className="h-9 w-9 rounded-full" />
          <Skeleton className="h-5 w-40 rounded-lg" />
        </div>
        <div className="flex items-center gap-3">
          <Skeleton className="h-8 w-24 rounded-full hidden md:block" />
          <Skeleton className="h-9 w-9 rounded-full" />
          <Skeleton className="h-9 w-36 rounded-full" />
        </div>
      </div>

      {/* Main Bento Skeleton */}
      <div className="flex-1 px-4 py-6 sm:px-6 md:px-8 lg:px-10">
        <div className="max-w-7xl mx-auto space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="space-y-2.5">
              <Skeleton className="h-5 w-28 rounded-full" />
              <Skeleton className="h-8 w-56 rounded-xl" />
              <Skeleton className="h-4 w-80 rounded-lg" />
            </div>
            <Skeleton className="h-10 w-44 rounded-full" />
          </div>

          <div className="grid sm:grid-cols-2 xl:grid-cols-4 gap-4">
            <MetricSkeleton />
            <MetricSkeleton />
            <MetricSkeleton />
            <MetricSkeleton />
          </div>

          <div className="grid lg:grid-cols-12 gap-6">
            <div className="lg:col-span-5">
              <CardSkeleton rows={5} />
            </div>
            <div className="lg:col-span-7">
              <CardSkeleton rows={6} />
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default Skeleton;
