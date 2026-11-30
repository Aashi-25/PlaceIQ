import { useState } from "react";
import { motion, AnimatePresence, useReducedMotion } from "framer-motion";
import { SNAPPY_SPRING, SMOOTH_SPRING, getMotionTransition } from "./motionConfig";

export function SpringHoverCard({
  children,
  actionText = "Explore",
  onAction,
  className = "",
  fabColor = "bg-[#1B4332] text-[#FAF6F0]",
}) {
  const [isHovered, setIsHovered] = useState(false);
  const prefersReducedMotion = useReducedMotion();

  return (
    <motion.div
      whileHover={prefersReducedMotion ? undefined : { y: -4, scale: 1.01 }}
      transition={getMotionTransition(prefersReducedMotion, SMOOTH_SPRING)}
      onHoverStart={() => setIsHovered(true)}
      onHoverEnd={() => setIsHovered(false)}
      onClick={onAction}
      className={`relative group transition-all duration-200 hover:border-emerald-600/45 hover:shadow-[0_14px_30px_-10px_rgba(27,67,50,0.16),0_4px_10px_rgba(28,25,23,0.06)] ${
        onAction ? "cursor-pointer" : ""
      } ${className}`}
    >
      {children}

      {onAction && (
        <motion.div
          layout
          transition={getMotionTransition(prefersReducedMotion, SNAPPY_SPRING)}
          className={`absolute bottom-4 right-4 flex items-center justify-center shadow-md cursor-pointer z-20 ${
            isHovered ? "px-4 py-2 rounded-full" : "w-9 h-9 rounded-full"
          } ${fabColor}`}
          onClick={(e) => {
            e.stopPropagation();
            onAction();
          }}
        >
          <motion.div layout className="flex items-center gap-2 whitespace-nowrap font-bold text-xs">
            <AnimatePresence mode="wait">
              {isHovered && (
                <motion.span
                  initial={{ opacity: 0, width: 0 }}
                  animate={{ opacity: 1, width: "auto" }}
                  exit={{ opacity: 0, width: 0 }}
                  transition={{ duration: 0.16 }}
                  className="uppercase tracking-wider text-[11px] overflow-hidden"
                >
                  {actionText}
                </motion.span>
              )}
            </AnimatePresence>
            <motion.span layout className="text-sm font-bold leading-none">
              ↗
            </motion.span>
          </motion.div>
        </motion.div>
      )}
    </motion.div>
  );
}
