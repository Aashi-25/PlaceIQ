import { createContext, useCallback, useContext, useState } from "react";
import { motion, AnimatePresence, useReducedMotion } from "framer-motion";
import { SNAPPY_SPRING, getMotionTransition } from "../motion/motionConfig";

const ToastContext = createContext(null);

const TONES = {
  success: {
    wrap: "bg-[#1B4332] text-[#FAF6F0] border-[#143325]",
    dot: "bg-emerald-400",
  },
  info: {
    wrap: "bg-stone-900 text-[#FAF6F0] border-stone-800",
    dot: "bg-amber-400",
  },
  error: {
    wrap: "bg-rose-900 text-rose-50 border-rose-800",
    dot: "bg-rose-300",
  },
};

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([]);
  const prefersReducedMotion = useReducedMotion();

  const dismiss = useCallback((id) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const push = useCallback(
    (message, tone = "success", duration = 3200) => {
      const id = `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
      setToasts((prev) => [...prev.slice(-3), { id, message, tone }]);
      if (duration > 0) {
        setTimeout(() => dismiss(id), duration);
      }
      return id;
    },
    [dismiss],
  );

  const api = {
    success: (msg, ms) => push(msg, "success", ms),
    info: (msg, ms) => push(msg, "info", ms),
    error: (msg, ms) => push(msg, "error", ms),
    dismiss,
  };

  return (
    <ToastContext.Provider value={api}>
      {children}
      <div
        aria-live="polite"
        className="fixed bottom-5 left-1/2 -translate-x-1/2 sm:left-auto sm:translate-x-0 sm:right-5 sm:bottom-20 z-50 flex flex-col gap-2 w-[calc(100vw-2rem)] sm:w-auto max-w-sm pointer-events-none"
      >
        <AnimatePresence>
          {toasts.map((t) => {
            const style = TONES[t.tone] || TONES.success;
            return (
              <motion.div
                key={t.id}
                initial={{ opacity: 0, y: 16, scale: 0.96 }}
                animate={{ opacity: 1, y: 0, scale: 1 }}
                exit={{ opacity: 0, y: 10, scale: 0.96 }}
                transition={getMotionTransition(prefersReducedMotion, SNAPPY_SPRING)}
                className={`pointer-events-auto flex items-center justify-between gap-3 px-4 py-3 rounded-2xl border shadow-xl text-xs font-semibold ${style.wrap}`}
              >
                <div className="flex items-center gap-2.5 min-w-0">
                  <span className={`w-2 h-2 rounded-full shrink-0 ${style.dot}`} />
                  <span className="leading-snug">{t.message}</span>
                </div>
                <button
                  type="button"
                  onClick={() => dismiss(t.id)}
                  className="opacity-70 hover:opacity-100 text-xs px-1 cursor-pointer shrink-0"
                  aria-label="Dismiss notification"
                >
                  ✕
                </button>
              </motion.div>
            );
          })}
        </AnimatePresence>
      </div>
    </ToastContext.Provider>
  );
}

export function useToast() {
  const ctx = useContext(ToastContext);
  if (ctx) return ctx;
  return {
    success: () => {},
    info: () => {},
    error: () => {},
    dismiss: () => {},
  };
}
