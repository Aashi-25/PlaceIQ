import { motion, AnimatePresence } from "framer-motion";

export function PerspectiveFlip({ activeKey, children, className = "" }) {
  return (
    <div className={`[perspective:1200px] ${className}`}>
      <AnimatePresence mode="wait">
        <motion.div
          key={activeKey}
          initial={{ rotateY: 90, opacity: 0 }}
          animate={{ rotateY: 0, opacity: 1 }}
          exit={{ rotateY: -90, opacity: 0 }}
          transition={{
            duration: 0.5,
            ease: [0.32, 0.72, 0, 1],
          }}
          className="[transform-style:preserve-3d] w-full"
        >
          {children}
        </motion.div>
      </AnimatePresence>
    </div>
  );
}
