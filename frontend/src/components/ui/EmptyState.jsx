import { Button } from "./Button";

function DefaultIcon() {
  return (
    <svg
      className="w-6 h-6 text-[#1B4332]"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.75}
      viewBox="0 0 24 24"
      aria-hidden="true"
    >
      <path
        strokeLinecap="round"
        strokeLinejoin="round"
        d="M20.25 7.5l-.625 10.632a2.25 2.25 0 01-2.247 2.118H6.622a2.25 2.25 0 01-2.247-2.118L3.75 7.5M10 11.25h4M3.375 7.5h17.25c.621 0 1.125-.504 1.125-1.125v-1.5c0-.621-.504-1.125-1.125-1.125H3.375c-.621 0-1.125.504-1.125 1.125v1.5c0 .621.504 1.125 1.125 1.125z"
      />
    </svg>
  );
}

export function EmptyState({
  icon = null,
  title = "Nothing to display yet",
  description = "Data will appear here once matching records or diagnostics are available.",
  action = null,
  actionLabel = null,
  onAction = null,
  className = "",
}) {
  return (
    <div
      className={`rounded-[28px] border border-dashed border-stone-300 bg-[#FAF6F0]/80 px-6 py-10 text-center flex flex-col items-center justify-center ${className}`}
    >
      <div className="w-11 h-11 rounded-full bg-emerald-100 border border-emerald-200/80 flex items-center justify-center mb-3.5 text-emerald-700">
        {icon || <DefaultIcon />}
      </div>
      <h3 className="text-sm font-semibold text-stone-900">{title}</h3>
      {description && (
        <p className="text-xs sm:text-sm text-stone-500 max-w-md mt-1 leading-relaxed">
          {description}
        </p>
      )}
      {(action || (actionLabel && onAction)) && (
        <div className="mt-4">
          {action || (
            <Button variant="secondary" size="sm" onClick={onAction}>
              {actionLabel}
            </Button>
          )}
        </div>
      )}
    </div>
  );
}

export default EmptyState;
