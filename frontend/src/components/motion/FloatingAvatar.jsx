import { motion } from "framer-motion";

export function FloatingAvatar({ src, alt = "Avatar", delay = 0, duration = 4, className = "w-14 h-14" }) {
  return (
    <motion.div
      animate={{
        y: [-8, 8, -8],
        rotate: [-2, 2, -2],
      }}
      transition={{
        duration: duration,
        repeat: Infinity,
        ease: "easeInOut",
        delay: delay,
      }}
      className={`rounded-full overflow-hidden border-2 border-white shadow-xl ${className}`}
    >
      <img src={src} alt={alt} className="w-full h-full object-cover" />
    </motion.div>
  );
}
