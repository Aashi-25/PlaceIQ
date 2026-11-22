import { useState, useRef, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import api from "../api/axios";
import { useAuth } from "../context/AuthContext";

export default function PlacementCopilot() {
  const { user, profile } = useAuth();
  const [isOpen, setIsOpen] = useState(false);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef(null);

  const role = profile?.role || "STUDENT";
  const isStudent = role === "STUDENT";

  const defaultSuggestions = isStudent
    ? [
        "Why am I locked out of TCS?",
        "How does DSA affect my OA probability?",
        "What should I improve to get selected?",
        "Summarize my placement profile",
      ]
    : [
        "Which factors cause highest lockout?",
        "Summarize cohort placement risk",
        "Which branch has highest lockout?",
        "Recommended interventions for backlogs",
      ];

  const [messages, setMessages] = useState([
    {
      id: "welcome",
      sender: "copilot",
      text: isStudent
        ? `Hello! I am your **PlaceIQ Placement Copilot**. I have access to your live academic data, company eligibility, and OA readiness. How can I help you today?`
        : `Hello Coordinator! I am the **PlaceIQ Analytics Copilot**. I have summarized your cohort's placement eligibility and risk distribution. What insights do you need?`,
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

  const renderFormatted = (text) => {
    // Basic Markdown format helper: handles bold (**text**), headers (### text), and bullet points
    return text.split("\n").map((line, idx) => {
      let cleanLine = line;

      if (cleanLine.startsWith("### ")) {
        return (
          <h4 key={idx} className="font-bold text-stone-900 mt-2 mb-1 text-sm">
            {cleanLine.replace("### ", "")}
          </h4>
        );
      }
      if (cleanLine.startsWith("- ") || cleanLine.startsWith("* ")) {
        const content = cleanLine.replace(/^[-*]\s+/, "");
        return (
          <li key={idx} className="ml-4 list-disc text-stone-700 text-xs my-0.5 leading-relaxed">
            <span dangerouslySetInnerHTML={{ __html: formatInline(content) }} />
          </li>
        );
      }
      if (/^\d+\.\s+/.test(cleanLine)) {
        const content = cleanLine.replace(/^\d+\.\s+/, "");
        return (
          <li key={idx} className="ml-4 list-decimal text-stone-700 text-xs my-0.5 leading-relaxed">
            <span dangerouslySetInnerHTML={{ __html: formatInline(content) }} />
          </li>
        );
      }
      if (!cleanLine.trim()) {
        return <div key={idx} className="h-1.5" />;
      }
      return (
        <p key={idx} className="text-xs text-stone-800 leading-relaxed my-0.5">
          <span dangerouslySetInnerHTML={{ __html: formatInline(cleanLine) }} />
        </p>
      );
    });
  };

  const formatInline = (str) => {
    return str
      .replace(/\*\*(.*?)\*\*/g, "<strong class='font-semibold text-stone-900'>$1</strong>")
      .replace(/\*(.*?)\*/g, "<em>$1</em>")
      .replace(/`([^`]+)`/g, "<code class='bg-stone-100 px-1 py-0.5 rounded text-[11px] font-mono text-emerald-800'>$1</code>");
  };

  return (
    <>
      {/* Floating Action Button */}
      <div className="fixed bottom-6 right-6 z-40">
        <motion.button
          whileHover={{ scale: 1.05 }}
          whileTap={{ scale: 0.95 }}
          onClick={() => setIsOpen(!isOpen)}
          className="flex items-center gap-2.5 px-4 py-3 bg-stone-900 text-white rounded-full shadow-2xl border border-stone-800 hover:bg-emerald-950 transition-all group"
          title="Open Placement Copilot"
        >
          <div className="relative">
            <div className="w-6 h-6 rounded-full bg-emerald-500/20 flex items-center justify-center text-emerald-400 group-hover:bg-emerald-500 group-hover:text-white transition-all">
              <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" strokeWidth={2} viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" d="M9.813 15.904L9 18.75l-.813-2.846a4.5 4.5 0 00-3.09-3.09L2.25 12l2.846-.813a4.5 4.5 0 003.09-3.09L9 5.25l.813 2.846a4.5 4.5 0 003.09 3.09L15.75 12l-2.846.813a4.5 4.5 0 00-3.09 3.09zM18.259 8.715L18 9.75l-.259-1.035a3.375 3.375 0 00-2.455-2.456L14.25 6l1.036-.259a3.375 3.375 0 002.455-2.456L18 2.25l.259 1.035a3.375 3.375 0 002.456 2.456L21.75 6l-1.035.259a3.375 3.375 0 00-2.456 2.456zM16.894 20.567L16.5 21.75l-.394-1.183a2.25 2.25 0 00-1.423-1.423L13.5 18.75l1.183-.394a2.25 2.25 0 001.423-1.423l.394-1.183.394 1.183a2.25 2.25 0 001.423 1.423l1.183.394-1.183.394a2.25 2.25 0 00-1.423 1.423z" />
              </svg>
            </div>
            <span className="absolute -top-0.5 -right-0.5 w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
          </div>
          <span className="text-xs font-semibold tracking-wide">Placement Copilot</span>
        </motion.button>
      </div>

      {/* Slide-out Drawer Panel */}
      <AnimatePresence>
        {isOpen && (
          <motion.div
            initial={{ opacity: 0, y: 30, scale: 0.95 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 30, scale: 0.95 }}
            transition={{ duration: 0.2 }}
            className="fixed bottom-20 right-6 w-96 max-w-[calc(100vw-2rem)] h-[580px] max-h-[calc(100vh-6rem)] bg-white rounded-2xl shadow-2xl border border-stone-200 flex flex-col z-50 overflow-hidden font-sans"
          >
            {/* Header */}
            <div className="p-3.5 bg-stone-900 text-white flex items-center justify-between border-b border-stone-800">
              <div className="flex items-center gap-2.5">
                <div className="w-7 h-7 rounded-lg bg-emerald-500/20 text-emerald-400 flex items-center justify-center font-bold text-xs">
                  AI
                </div>
                <div>
                  <h3 className="text-xs font-bold tracking-tight flex items-center gap-1.5">
                    Placement Copilot
                    <span className="text-[10px] px-1.5 py-0.2 rounded bg-emerald-500/20 text-emerald-300 font-mono font-normal">
                      {isStudent ? "Student Portal" : "TnP Analytics"}
                    </span>
                  </h3>
                  <p className="text-[10px] text-stone-400">Powered by PlaceIQ & Google Gemini</p>
                </div>
              </div>
              <div className="flex items-center gap-1">
                <button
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
                  className="text-stone-400 hover:text-stone-200 text-[11px] p-1.5 rounded"
                  title="Clear conversation"
                >
                  <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" strokeWidth={2} viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" d="M16.023 9.348h4.992v-.001M2.985 19.644v-4.992m0 0h4.992m-4.993 0l3.181 3.183a8.25 8.25 0 0013.803-3.7M4.031 9.865a8.25 8.25 0 0113.803-3.7l3.181 3.182m0-4.991v4.99" />
                  </svg>
                </button>
                <button
                  onClick={() => setIsOpen(false)}
                  className="text-stone-400 hover:text-white p-1.5 rounded"
                >
                  <svg className="w-4 h-4" fill="none" stroke="currentColor" strokeWidth={2} viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
                  </svg>
                </button>
              </div>
            </div>

            {/* Message Feed */}
            <div className="flex-1 p-3.5 overflow-y-auto space-y-3 bg-[#FAF8F5]">
              {messages.map((msg) => (
                <div
                  key={msg.id}
                  className={`flex flex-col ${msg.sender === "user" ? "items-end" : "items-start"}`}
                >
                  <div
                    className={`max-w-[85%] rounded-xl p-3 text-xs shadow-sm ${
                      msg.sender === "user"
                        ? "bg-stone-900 text-white rounded-br-none"
                        : msg.isError
                        ? "bg-rose-50 text-rose-800 border border-rose-200 rounded-bl-none"
                        : "bg-white text-stone-800 border border-stone-200 rounded-bl-none"
                    }`}
                  >
                    {msg.sender === "user" ? (
                      <p className="whitespace-pre-wrap">{msg.text}</p>
                    ) : (
                      renderFormatted(msg.text)
                    )}
                  </div>
                  <span className="text-[9px] text-stone-400 mt-1 px-1">{msg.time}</span>
                </div>
              ))}

              {loading && (
                <div className="flex items-center gap-2 p-2 bg-white rounded-xl border border-stone-200 w-28 text-stone-500 shadow-sm">
                  <div className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-bounce" />
                  <div className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-bounce [animation-delay:0.2s]" />
                  <div className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-bounce [animation-delay:0.4s]" />
                  <span className="text-[10px] text-stone-400 ml-1">Analyzing</span>
                </div>
              )}
              <div ref={messagesEndRef} />
            </div>

            {/* Quick Suggestions */}
            <div className="p-2 bg-white border-t border-stone-100 flex gap-1.5 overflow-x-auto no-scrollbar">
              {defaultSuggestions.map((sug, i) => (
                <button
                  key={i}
                  disabled={loading}
                  onClick={() => handleSend(sug)}
                  className="whitespace-nowrap px-2.5 py-1 rounded-full bg-stone-100 hover:bg-emerald-50 hover:text-emerald-800 text-[10px] text-stone-600 transition-colors border border-stone-200 font-medium shrink-0 disabled:opacity-50"
                >
                  {sug}
                </button>
              ))}
            </div>

            {/* Input Bar */}
            <form
              onSubmit={(e) => {
                e.preventDefault();
                handleSend();
              }}
              className="p-2.5 bg-white border-t border-stone-200 flex items-center gap-2"
            >
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder={isStudent ? "Ask about your readiness or eligibility..." : "Ask about cohort stats or risks..."}
                className="flex-1 text-xs bg-stone-50 border border-stone-200 rounded-lg px-3 py-2 outline-none focus:border-emerald-600 focus:bg-white text-stone-900 transition-all placeholder:text-stone-400"
              />
              <button
                type="submit"
                disabled={!input.trim() || loading}
                className="p-2 bg-stone-900 text-white rounded-lg hover:bg-emerald-600 disabled:opacity-40 transition-colors shrink-0"
              >
                <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" strokeWidth={2.5} viewBox="0 0 24 24">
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
