import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";

export function SpringHoverCard({
  children,
  actionText = "Explore",
  onAction,
  className = "",
  fabColor = "bg-emerald-500 text-white",
}) {
  const [isHovered, setIsHovered] = useState(false);

  return (
    <motion.div
      whileHover={{ y: -6, scale: 1.015 }}
      transition={{ type: "spring", stiffness: 350, damping: 25 }}
      onHoverStart={() => setIsHovered(true)}
      onHoverEnd={() => setIsHovered(false)}
      className={`relative group ${className}`}
    >
      {children}

      {/* Expanding FAB at bottom right */}
      <motion.div
        layout
        transition={{ type: "spring", stiffness: 400, damping: 30 }}
        className={`absolute bottom-6 right-6 flex items-center justify-center shadow-lg cursor-pointer z-20 ${
          isHovered ? "px-4 py-2 rounded-full" : "w-10 h-10 rounded-full"
        } ${fabColor}`}
        onClick={(e) => {
          e.stopPropagation();
          if (onAction) onAction();
        }}
      >
        <motion.div layout className="flex items-center gap-2 whitespace-nowrap font-bold text-xs">
          <AnimatePresence mode="wait">
            {isHovered && (
              <motion.span
                initial={{ opacity: 0, width: 0 }}
                animate={{ opacity: 1, width: "auto" }}
                exit={{ opacity: 0, width: 0 }}
                transition={{ duration: 0.2 }}
                className="uppercase tracking-wider text-[11px]"
              >
                {actionText}
              </motion.span>
            )}
          </AnimatePresence>
          <motion.span layout className="text-sm font-bold">
            ↗
          </motion.span>
        </motion.div>
      </motion.div>
    </motion.div>
  );
}
