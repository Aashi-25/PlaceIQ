import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";

export function CenterCarousel({ items = [], renderItem, className = "" }) {
  const [activeIndex, setActiveIndex] = useState(0);

  if (!items || items.length === 0) return null;

  const handlePrev = () => {
    setActiveIndex((prev) => (prev === 0 ? items.length - 1 : prev - 1));
  };

  const handleNext = () => {
    setActiveIndex((prev) => (prev === items.length - 1 ? 0 : prev + 1));
  };

  return (
    <div className={`flex flex-col items-center w-full ${className}`}>
      {/* Carousel Track */}
      <div className="relative w-full max-w-5xl h-[380px] flex items-center justify-center overflow-hidden py-6">
        <div className="flex items-center justify-center gap-4 md:gap-8 w-full">
          {[-1, 0, 1].map((offset) => {
            const index = (activeIndex + offset + items.length) % items.length;
            const isCenter = offset === 0;

            return (
              <motion.div
                key={`${index}-${offset}`}
                initial={false}
                animate={{
                  scale: isCenter ? 1.05 : 0.9,
                  opacity: isCenter ? 1 : 0.6,
                  filter: isCenter ? "grayscale(0%)" : "grayscale(100%)",
                  zIndex: isCenter ? 30 : 10,
                }}
                transition={{
                  duration: 0.6,
                  ease: [0.32, 0.72, 0, 1],
                }}
                onClick={() => setActiveIndex(index)}
                className={`cursor-pointer shrink-0 transition-shadow ${
                  isCenter ? "shadow-2xl z-30" : "shadow-md"
                }`}
              >
                {renderItem(items[index], isCenter)}
              </motion.div>
            );
          })}
        </div>
      </div>

      {/* Navigation Controls */}
      <div className="flex items-center gap-6 mt-6">
        <button
          type="button"
          onClick={handlePrev}
          className="w-10 h-10 rounded-full border border-stone-300 hover:border-stone-900 bg-white flex items-center justify-center text-stone-800 font-bold transition-all hover:scale-110 active:scale-95 shadow-sm"
        >
          ←
        </button>

        {/* Indicator dots */}
        <div className="flex items-center gap-2">
          {items.map((_, idx) => (
            <button
              key={idx}
              onClick={() => setActiveIndex(idx)}
              className={`h-2.5 rounded-full transition-all duration-300 ${
                idx === activeIndex
                  ? "w-8 bg-emerald-500"
                  : "w-2.5 bg-stone-300 hover:bg-stone-400"
              }`}
            />
          ))}
        </div>

        <button
          type="button"
          onClick={handleNext}
          className="w-10 h-10 rounded-full border border-stone-300 hover:border-stone-900 bg-white flex items-center justify-center text-stone-800 font-bold transition-all hover:scale-110 active:scale-95 shadow-sm"
        >
          →
        </button>
      </div>
    </div>
  );
}
