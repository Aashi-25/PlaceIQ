export const SNAPPY_SPRING = { type: "spring", stiffness: 400, damping: 30 };

export const SMOOTH_SPRING = { type: "spring", stiffness: 280, damping: 26 };

export const INSTANT_TRANSITION = { duration: 0.01 };

export const staggerContainer = {
  hidden: { opacity: 0 },
  show: {
    opacity: 1,
    transition: {
      staggerChildren: 0.05,
    },
  },
};

export const fadeUpItem = {
  hidden: { opacity: 0, y: 12 },
  show: {
    opacity: 1,
    y: 0,
    transition: SMOOTH_SPRING,
  },
};

export function getMotionTransition(prefersReducedMotion, preset = SMOOTH_SPRING) {
  return prefersReducedMotion ? INSTANT_TRANSITION : preset;
}
