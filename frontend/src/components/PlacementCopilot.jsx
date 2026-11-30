import { useState, useRef, useEffect } from "react";
import { motion, AnimatePresence, useReducedMotion } from "framer-motion";
import api from "../api/axios";
import { useAuth } from "../context/AuthContext";
import { Badge } from "./ui";
import { SNAPPY_SPRING, getMotionTransition } from "./motion";

export default function PlacementCopilot() {
  const { user, profile } = useAuth();
  const [isOpen, setIsOpen] = useState(false);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef(null);

  const role = profile?.role || "STUDENT";
  const isStudent = role === "STUDENT";

  const prefersReducedMotion = useReducedMotion();

  const defaultSuggestions = isStudent
    ? [
        "Why am I blocked from some companies?",
        "What should I improve this week?",
        "How can I boost my online test chance?",
        "Summarize my placement profile",
      ]
    : [
        "Where are students getting stuck most?",
        "Summarize cohort placement risk",
        "Which branch has the most blocked students?",
        "Recommended action plans for backlogs",
      ];

  const [messages, setMessages] = useState([
    {
      id: "welcome",
      sender: "copilot",
      text: isStudent
        ? "Hi! I'm your **PlaceIQ Copilot**. Ask me about which companies you qualify for, your online test chance, or what to improve next."
        : "Hello Coordinator! I'm the **PlaceIQ Analytics Copilot**. I have your cohort's eligibility and readiness summary ready. What would you like to check?",
      time: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
    },
  ]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    if (isOpen) {
      scrollToBottom();
    }
  }, [messages, isOpen]);

  if (!user) return null;

  const handleSend = async (questionText) => {
    const textToSend = questionText || input.trim();
    if (!textToSend || loading) return;

    const userMsg = {
      id: `u-${Date.now()}`,
      sender: "user",
      text: textToSend,
      time: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
    };

    setMessages((prev) => [...prev, userMsg]);
    if (!questionText) setInput("");
    setLoading(true);

    try {
      const res = await api.post("/api/chat", {
        question: textToSend,
        context_type: isStudent ? "student" : "cohort",
      });

      const aiMsg = {
        id: `ai-${Date.now()}`,
        sender: "copilot",
        text: res.data.answer,
        time: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
      };
      setMessages((prev) => [...prev, aiMsg]);
    } catch (err) {
      const errMsg = {
        id: `err-${Date.now()}`,
        sender: "copilot",
        isError: true,
        text:
          err.response?.data?.detail ||
          "Sorry, I encountered an issue retrieving placement insights. Please try again shortly.",
        time: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
      };
      setMessages((prev) => [...prev, errMsg]);
    } finally {
      setLoading(false);
    }
  };

  const formatInline = (str) =>
    str
      .replace(/\*\*(.*?)\*\*/g, "<strong class='font-semibold text-stone-900'>$1</strong>")
      .replace(/\*(.*?)\*/g, "<em>$1</em>")
      .replace(
        /`([^`]+)`/g,
        "<code class='bg-[#FAF6F0] border border-[#E7DFD3] px-1 py-0.5 rounded text-[11px] font-mono text-[#1B4332]'>$1</code>",
      );

  const renderFormatted = (text) =>
    text.split("\n").map((line, idx) => {
      if (line.startsWith("### ")) {
        return (
          <h4 key={idx} className="font-semibold text-stone-900 mt-2 mb-1 text-sm">
            {line.replace("### ", "")}
          </h4>
        );
      }
      if (line.startsWith("- ") || line.startsWith("* ")) {
        const content = line.replace(/^[-*]\s+/, "");
        return (
          <li key={idx} className="ml-4 list-disc text-stone-700 text-xs my-0.5 leading-relaxed">
            <span dangerouslySetInnerHTML={{ __html: formatInline(content) }} />
          </li>
        );
      }
      if (/^\d+\.\s+/.test(line)) {
        const content = line.replace(/^\d+\.\s+/, "");
        return (
          <li key={idx} className="ml-4 list-decimal text-stone-700 text-xs my-0.5 leading-relaxed">
            <span dangerouslySetInnerHTML={{ __html: formatInline(content) }} />
          </li>
        );
      }
      if (!line.trim()) {
        return <div key={idx} className="h-1.5" />;
      }
      return (
        <p key={idx} className="text-xs text-stone-800 leading-relaxed my-0.5">
          <span dangerouslySetInnerHTML={{ __html: formatInline(line) }} />
        </p>
      );
    });

  return (
    <>
      <div className="fixed bottom-5 right-5 z-40">
        <motion.button
          whileHover={{ scale: 1.03 }}
          whileTap={{ scale: 0.97 }}
          onClick={() => setIsOpen(!isOpen)}
          className="flex items-center gap-2.5 px-4 py-3 bg-stone-900 text-white rounded-full shadow-2xl border border-stone-800 hover:bg-emerald-950 transition-colors group cursor-pointer"
          title="Open Placement Copilot"
        >
          <div className="relative">
            <div className="w-6 h-6 rounded-full bg-emerald-400/20 flex items-center justify-center text-emerald-300 group-hover:bg-emerald-500 group-hover:text-white transition-all">
              <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" strokeWidth={2} viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" d="M9.813 15.904L9 18.75l-.813-2.846a4.5 4.5 0 00-3.09-3.09L2.25 12l2.846-.813a4.5 4.5 0 003.09-3.09L9 5.25l.813 2.846a4.5 4.5 0 003.09 3.09L15.75 12l-2.846.813a4.5 4.5 0 00-3.09 3.09z" />
              </svg>
            </div>
            <span className="absolute -top-0.5 -right-0.5 w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
          </div>
          <span className="text-xs font-semibold tracking-tight">Placement Copilot</span>
        </motion.button>
      </div>

      <AnimatePresence>
        {isOpen && (
          <motion.div
            initial={{ opacity: 0, y: 24, scale: 0.96 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 24, scale: 0.96 }}
            transition={getMotionTransition(prefersReducedMotion, SNAPPY_SPRING)}
            className="fixed bottom-20 right-5 w-96 max-w-[calc(100vw-2rem)] h-[560px] max-h-[calc(100vh-6.5rem)] bg-[#FFFDF9] rounded-[28px] shadow-2xl border border-[#DFD4C2] flex flex-col z-50 overflow-hidden font-sans"
          >
            <div className="p-3.5 bg-stone-900 text-white flex items-center justify-between border-b border-stone-800">
              <div className="flex items-center gap-2.5 min-w-0">
                <div className="w-7 h-7 rounded-xl bg-emerald-400/20 text-emerald-200 flex items-center justify-center font-mono font-bold text-xs shrink-0">
                  IQ
                </div>
                <div className="min-w-0">
                  <h3 className="text-xs font-semibold tracking-tight flex items-center gap-1.5">
                    <span>Placement Copilot</span>
                    <Badge variant="neutral" size="sm" className="bg-white/10 text-[#FAF6F0] border-white/15">
                      {isStudent ? "Student" : "Cohort"}
                    </Badge>
                  </h3>
                  <p className="text-[10px] text-emerald-100/75 truncate">
                    Ask about your scores, companies &amp; next steps
                  </p>
                </div>
              </div>
              <div className="flex items-center gap-1">
                <button
                  type="button"
                  onClick={() =>
                    setMessages([
                      {
                        id: "welcome",
                        sender: "copilot",
                        text: "Conversation cleared. How can I assist your placement preparation?",
                        time: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
                      },
                    ])
                  }
                  className="text-emerald-100/80 hover:text-white p-1.5 rounded-lg hover:bg-white/10 transition-colors"
                  title="Clear conversation"
                  aria-label="Clear conversation"
                >
                  <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" strokeWidth={2} viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" d="M16.023 9.348h4.992v-.001M2.985 19.644v-4.992m0 0h4.992m-4.993 0l3.181 3.183a8.25 8.25 0 0013.803-3.7M4.031 9.865a8.25 8.25 0 0113.803-3.7l3.181 3.182m0-4.991v4.99" />
                  </svg>
                </button>
                <button
                  type="button"
                  onClick={() => setIsOpen(false)}
                  className="text-emerald-100/80 hover:text-white p-1.5 rounded-lg hover:bg-white/10 transition-colors"
                  aria-label="Close Copilot"
                >
                  <svg className="w-4 h-4" fill="none" stroke="currentColor" strokeWidth={2} viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
                  </svg>
                </button>
              </div>
            </div>

            <div className="flex-1 p-3.5 overflow-y-auto space-y-3 bg-[#FAF6F0]">
              {messages.map((msg) => (
                <div
                  key={msg.id}
                  className={`flex flex-col ${msg.sender === "user" ? "items-end" : "items-start"}`}
                >
                  <div
                    className={`max-w-[85%] rounded-2xl p-3 text-xs shadow-2xs ${
                      msg.sender === "user"
                        ? "bg-[#1B4332] text-[#FAF6F0] rounded-br-sm"
                        : msg.isError
                          ? "bg-rose-50 text-rose-800 border border-rose-200 rounded-bl-sm"
                          : "bg-[#F3ECE1] text-stone-800 border border-[#E3D8C8] rounded-bl-sm"
                    }`}
                  >
                    {msg.sender === "user" ? (
                      <p className="whitespace-pre-wrap leading-relaxed">{msg.text}</p>
                    ) : (
                      renderFormatted(msg.text)
                    )}
                  </div>
                  <span className="text-[10px] font-mono tabular-nums text-stone-400 mt-1 px-1">
                    {msg.time}
                  </span>
                </div>
              ))}

              {loading && (
                <div className="flex items-center gap-2 p-2.5 bg-[#F3ECE1] rounded-2xl border border-[#E3D8C8] w-32 text-stone-600 shadow-2xs">
                  <div className="w-1.5 h-1.5 rounded-full bg-[#1B4332] animate-bounce" />
                  <div className="w-1.5 h-1.5 rounded-full bg-[#1B4332] animate-bounce [animation-delay:0.15s]" />
                  <div className="w-1.5 h-1.5 rounded-full bg-[#1B4332] animate-bounce [animation-delay:0.3s]" />
                  <span className="text-[11px] font-medium text-stone-600 ml-1">Analyzing</span>
                </div>
              )}
              <div ref={messagesEndRef} />
            </div>

            <div className="px-3 py-2 bg-[#FFFDF9] border-t border-[#EFE7DA] flex gap-1.5 overflow-x-auto no-scrollbar">
              {defaultSuggestions.map((sug, i) => (
                <button
                  type="button"
                  key={i}
                  disabled={loading}
                  onClick={() => handleSend(sug)}
                  className="whitespace-nowrap px-2.5 py-1 rounded-full bg-[#F3ECE1] hover:bg-[#E7F0EA] hover:text-[#143325] text-[10px] text-stone-700 transition-colors border border-[#E3D8C8] font-medium shrink-0 disabled:opacity-50"
                >
                  {sug}
                </button>
              ))}
            </div>

            <form
              onSubmit={(e) => {
                e.preventDefault();
                handleSend();
              }}
              className="p-2.5 bg-[#FFFDF9] border-t border-[#E7DFD3] flex items-center gap-2"
            >
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder={
                  isStudent
                    ? "Ask about readiness or eligibility..."
                    : "Ask about cohort stats or risks..."
                }
                className="flex-1 text-xs bg-[#FAF6F0] border border-[#DDD3C4] rounded-xl px-3 py-2 outline-none focus:border-emerald-600 focus:bg-[#FFFDF9] text-stone-900 transition-all placeholder:text-stone-400"
              />
              <button
                type="submit"
                disabled={!input.trim() || loading}
                className="p-2 bg-[#1B4332] text-[#FAF6F0] rounded-xl hover:bg-[#143325] disabled:opacity-40 transition-colors shrink-0 active:scale-95"
                aria-label="Send message"
              >
                <svg className="w-4 h-4" fill="none" stroke="currentColor" strokeWidth={2.2} viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" d="M6 12L3.269 3.126A59.768 59.768 0 0121.485 12 59.77 59.77 0 013.27 20.876L5.999 12zm0 0h7.5" />
                </svg>
              </button>
            </form>
          </motion.div>
        )}
      </AnimatePresence>
    </>
  );
}
