export function BrandLogo({ size = "md", showText = true, className = "" }) {
  const dim =
    size === "sm"
      ? "w-8 h-8 rounded-xl"
      : size === "lg"
        ? "w-11 h-11 rounded-2xl"
        : "w-9 h-9 rounded-xl";

  return (
    <span className={`inline-flex items-center gap-2.5 shrink-0 ${className}`}>
      <img
        src="/placeiq-logo.jpg"
        alt="PlaceIQ"
        className={`${dim} object-cover shadow-[0_4px_12px_-2px_rgba(27,67,50,0.28),0_1px_2px_rgba(28,25,23,0.12)] border border-stone-200/80 shrink-0`}
      />
      {showText && (
        <span className="font-extrabold uppercase tracking-widest text-sm sm:text-base text-stone-900 leading-none">
          PlaceIQ
        </span>
      )}
    </span>
  );
}

export default BrandLogo;
