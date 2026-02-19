import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { motion } from "framer-motion";
import { useNavigate } from "react-router-dom";
import { apiRequest } from "../api/client.js";
import { useAuth } from "../context/AuthContext";
import ThemeToggle from "../components/ThemeToggle";
import FileUploadButton from "../components/FileUploadButton";
import EconomicWidget from "../components/EconomicWidget";
import PeriodicAnalysisPanel from "../components/PeriodicAnalysisPanel";
import LeftSidebar from "../components/LeftSidebar";
import RightSidebar from "../components/RightSidebar";

export default function Chat() {
  const navigate = useNavigate();
  const { user, logout } = useAuth();
  const userId = user?.id;
  const businessId = user?.business_id;
  const [messages, setMessages] = useState([
    {
      sender: "agent",
      content: "Hola, ¿te ayudo con tus tareas? Podés usar las categorías del panel derecho o escribir directamente tu consulta."
    }
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [actionLoading, setActionLoading] = useState(false);
  const [error, setError] = useState(null);
  const [attachedFiles, setAttachedFiles] = useState([]);

  // Conversation state
  const [currentConversation, setCurrentConversation] = useState(null);

  // Sidebar state
  const [leftSidebarCollapsed, setLeftSidebarCollapsed] = useState(false);
  const [rightSidebarCollapsed, setRightSidebarCollapsed] = useState(false);

  // Resizable sidebar widths
  const [leftWidth, setLeftWidth] = useState(() => {
    const saved = localStorage.getItem('leftSidebarWidth');
    return saved ? parseInt(saved, 10) : 280;
  });
  const [rightWidth, setRightWidth] = useState(() => {
    const saved = localStorage.getItem('rightSidebarWidth');
    return saved ? parseInt(saved, 10) : 320;
  });
  const resizingRef = useRef(null); // 'left' | 'right' | null
  const leftWidthRef = useRef(leftWidth);
  const rightWidthRef = useRef(rightWidth);

  // Periodic analysis state
  const [analysisPanel, setAnalysisPanel] = useState(null); // { type, data }
  const [analysisLoading, setAnalysisLoading] = useState(null); // 'weekly' | 'monthly' | null
  const [reminders, setReminders] = useState([]);
  const [periodicStatus, setPeriodicStatus] = useState({
    weekly_available: false,
    monthly_available: false,
    weekly_count: 0
  });

  const scrollRef = useRef(null);

  useEffect(() => {
    scrollRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages.length]);

  // Initialize and persist sidebar state
  useEffect(() => {
    const leftCollapsed = localStorage.getItem('leftSidebarCollapsed') === 'true';
    const rightCollapsed = localStorage.getItem('rightSidebarCollapsed') === 'true';

    // En mobile, iniciar colapsado
    if (window.innerWidth < 1024) {
      setLeftSidebarCollapsed(true);
      setRightSidebarCollapsed(true);
    } else {
      setLeftSidebarCollapsed(leftCollapsed);
      setRightSidebarCollapsed(rightCollapsed);
    }
  }, []);

  useEffect(() => {
    if (window.innerWidth >= 1024) {
      localStorage.setItem('leftSidebarCollapsed', leftSidebarCollapsed);
      localStorage.setItem('rightSidebarCollapsed', rightSidebarCollapsed);
    }
  }, [leftSidebarCollapsed, rightSidebarCollapsed]);

  useEffect(() => {
    leftWidthRef.current = leftWidth;
  }, [leftWidth]);

  useEffect(() => {
    rightWidthRef.current = rightWidth;
  }, [rightWidth]);

  // Resize handlers for sidebars
  const handleResizeStart = useCallback((side) => (e) => {
    e.preventDefault();
    resizingRef.current = side;
    document.body.style.cursor = 'col-resize';
    document.body.style.userSelect = 'none';

    const startX = e.clientX;
    const startWidth = side === 'left' ? leftWidthRef.current : rightWidthRef.current;

    const handleMouseMove = (moveEvent) => {
      const delta = moveEvent.clientX - startX;
      const newWidth = side === 'left'
        ? Math.max(200, Math.min(450, startWidth + delta))
        : Math.max(220, Math.min(450, startWidth - delta));

      if (side === 'left') {
        leftWidthRef.current = newWidth;
        setLeftWidth(newWidth);
      } else {
        rightWidthRef.current = newWidth;
        setRightWidth(newWidth);
      }
    };

    const handleMouseUp = () => {
      resizingRef.current = null;
      document.body.style.cursor = '';
      document.body.style.userSelect = '';
      document.removeEventListener('mousemove', handleMouseMove);
      document.removeEventListener('mouseup', handleMouseUp);

      // Persist
      if (side === 'left') {
        localStorage.setItem('leftSidebarWidth', leftWidthRef.current.toString());
      } else {
        localStorage.setItem('rightSidebarWidth', rightWidthRef.current.toString());
      }
    };

    document.addEventListener('mousemove', handleMouseMove);
    document.addEventListener('mouseup', handleMouseUp);
  }, []);

  // Fetch pending reminders and status on mount
  useEffect(() => {
    if (!businessId) return;

    // Reminders
    apiRequest(`/periodic/reminders/${businessId}`)
      .then((data) => setReminders(data.reminders || []))
      .catch(() => { });

    // Status
    apiRequest(`/periodic/status/${businessId}`)
      .then((data) => setPeriodicStatus(data))
      .catch(() => { });
  }, [businessId]);

  // Load messages when conversation changes
  useEffect(() => {
    if (currentConversation) {
      setLoading(true);
      apiRequest(`/conversations/${currentConversation.id}/messages`)
        .then((msgs) => {
          setMessages(msgs.map(m => ({
            sender: m.role === 'assistant' ? 'agent' : 'user',
            content: m.content,
            decision: m.meta?.decision, // Assuming decision might be stored in meta if needed, though currently it's not fully mapped
            files: m.meta?.files || []
          })));
        })
        .catch(err => console.error("Error loading messages", err))
        .finally(() => setLoading(false));
    } else {
      // Reset to default
      setMessages([
        {
          sender: "agent",
          content: "Hola, ¿te ayudo con tus tareas? Podés usar las categorías del panel derecho o escribir directamente tu consulta."
        }
      ]);
    }
  }, [currentConversation]);

  const hasWeeklyReminder = reminders.some((r) => r.type === "weekly");
  const hasMonthlyReminder = reminders.some((r) => r.type === "monthly");

  const openAnalysis = async (type) => {
    if (analysisLoading) return;
    // Toggle off if already open
    if (analysisPanel?.type === type) {
      setAnalysisPanel(null);
      return;
    }
    setAnalysisLoading(type);
    try {
      const data = await apiRequest(`/periodic/analysis/${type}/${businessId}`);
      setAnalysisPanel({ type, data });
      // Mark reminder as acted if one exists
      const reminder = reminders.find((r) => r.type === type);
      if (reminder) {
        apiRequest(`/periodic/reminders/${reminder.id}/act`, { method: "POST" }).catch(() => { });
        setReminders((prev) => prev.filter((r) => r.id !== reminder.id));
      }
    } catch {
      setError(`No se pudo cargar el análisis ${type === "weekly" ? "semanal" : "mensual"}`);
    } finally {
      setAnalysisLoading(null);
    }
  };

  const startPeriodicConversation = async (type) => {
    if (loading) return;
    setLoading(true);
    try {
      const data = await apiRequest(`/periodic/${type}/start`, {
        method: "POST",
        body: JSON.stringify({ business_id: businessId })
      });

      setCurrentConversation({
        id: data.conversation_id,
        type: type,
        title: type === 'weekly' ? 'Decisión Semanal' : 'Decisión Mensual'
      });
      // The effect will load the initial message, or we can set it manually here but effect is safer
    } catch (err) {
      setError(`No se pudo iniciar la decisión ${type}`);
    } finally {
      setLoading(false);
    }
  };

  const lastDecision = useMemo(() => {
    return messages
      .slice()
      .reverse()
      .find((msg) => msg.decision)?.decision;
  }, [messages]);

  const sendMessage = async (overrideText = null, categoryHint = null, forceNewConversation = false) => {
    const text = overrideText || input.trim();
    if (!text || loading) return;

    setError(null);
    const newMessage = { sender: "user", content: text, files: attachedFiles };
    setMessages((prev) => [...prev, newMessage]);
    setInput("");
    setAttachedFiles([]);
    setLoading(true);

    try {
      const body = {
        user_id: userId,
        business_id: businessId,
        conversation_id: forceNewConversation ? null : currentConversation?.id,
        message: text,
        channel: "web"
      };
      if (categoryHint) body.category_hint = categoryHint;

      const data = await apiRequest("/chat", {
        method: "POST",
        body: JSON.stringify(body)
      });

      setMessages((prev) => [
        ...prev,
        { sender: "agent", content: data.agent_message, decision: data.decision }
      ]);

      if (data.conversation_id && (forceNewConversation || !currentConversation)) {
        setCurrentConversation({
          id: data.conversation_id,
          type: "general",
          title: data.conversation_title || "Nueva conversación"
        });
      }

    } catch (error) {
      setError(error.message || "Error");
      setMessages((prev) => [
        ...prev,
        { sender: "agent", content: "Ups, hubo un problema. Probá de nuevo." }
      ]);
    } finally {
      setLoading(false);
    }
  };

  async function authorize(decisionId, chosenOption) {
    if (!decisionId || actionLoading) return;
    setActionLoading(true);
    setError(null);

    try {
      await apiRequest(`/decisions/${decisionId}/authorize`, {
        method: "POST",
        body: JSON.stringify({
          user_id: userId,
          chosen_option: chosenOption,
          confirmed: true
        })
      });

      setMessages((prev) => [
        ...prev,
        {
          sender: "agent",
          content: "✅ Listo. Registré tu decisión y la voy a tener en cuenta para las próximas sugerencias."
        }
      ]);
    } catch (error) {
      setError(error.message || "Error");
      setMessages((prev) => [
        ...prev,
        { sender: "agent", content: "No pude registrar la autorización. Probá de nuevo." }
      ]);
    } finally {
      setActionLoading(false);
    }
  }

  const handleKeyPress = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  // Start fresh chat
  const handleNewChat = () => {
    setCurrentConversation(null);
    setAnalysisPanel(null);
    setError(null);
    setInput("");
    setAttachedFiles([]);
  };

  const handleCategorySelect = (message, categoryId) => {
    // Start a new chat for each category click
    setCurrentConversation(null);
    setAnalysisPanel(null);
    setError(null);
    setAttachedFiles([]);
    setMessages([
      {
        sender: "agent",
        content: "Hola, ¿te ayudo con tus tareas? Podés usar las categorías del panel derecho o escribir directamente tu consulta."
      }
    ]);
    // Send message with category hint after state reset
    setTimeout(() => sendMessage(message, categoryId, true), 50);
  };

  const handleFileSelect = (files) => {
    setAttachedFiles((prev) => [...prev, ...files]);
  };

  const removeFile = (index) => {
    setAttachedFiles((prev) => prev.filter((_, i) => i !== index));
  };

  return (
    <main className="flex h-screen overflow-hidden theme-transition">
      {/* Left Sidebar */}
      {!leftSidebarCollapsed && (
        <>
          <LeftSidebar
            businessId={businessId}
            currentConversation={currentConversation}
            onNewChat={handleNewChat}
            onSelectConversation={setCurrentConversation}
            onOpenAutomatizaciones={() => navigate("/automatizaciones")}
            collapsed={leftSidebarCollapsed}
            onToggle={() => setLeftSidebarCollapsed(!leftSidebarCollapsed)}
            style={{ width: `${leftWidth}px` }}
          />
          <div
            className={`resize-handle ${resizingRef.current === 'left' ? 'active' : ''}`}
            onMouseDown={handleResizeStart('left')}
          />
        </>
      )}

      {/* Main Chat Area */}
      <div className="flex flex-col flex-1 h-screen min-w-0">
        {/* Simplified Header */}
        <header className="flex items-center justify-between px-4 sm:px-6 py-3 border-b border-border-light dark:border-border-dark bg-bg-primary">
          <div className="flex items-center gap-2 sm:gap-3">
            {/* Mobile hamburger menu */}
            <button
              onClick={() => setLeftSidebarCollapsed(!leftSidebarCollapsed)}
              className="p-2 hover:bg-bg-secondary rounded-lg transition-colors"
              title={leftSidebarCollapsed ? "Mostrar panel izquierdo" : "Ocultar panel izquierdo"}
              aria-label="Toggle left sidebar"
            >
              <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                {leftSidebarCollapsed ? (
                  <>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M4 6h16M4 12h16M4 18h16" />
                  </>
                ) : (
                  <path strokeLinecap="round" strokeLinejoin="round" d="M11 19l-7-7 7-7m8 14l-7-7 7-7" />
                )}
              </svg>
            </button>

            {currentConversation && (
              <span className="text-xs font-semibold px-3 py-1.5 rounded-full bg-brand-100 dark:bg-brand-900/30 text-brand-700 dark:text-brand-300 truncate max-w-[140px] sm:max-w-none">
                {currentConversation.title || "Conversación"}
              </span>
            )}
          </div>

          <div className="flex items-center gap-1 sm:gap-2">
            <ThemeToggle />
            <button onClick={async () => { await logout(); navigate("/"); }} className="text-sm px-2 sm:px-3 py-1.5 hover:bg-bg-secondary rounded-lg transition-colors hidden sm:inline-flex">
              Salir
            </button>
            <button onClick={async () => { await logout(); navigate("/"); }} className="p-2 hover:bg-bg-secondary rounded-lg transition-colors sm:hidden" aria-label="Cerrar sesión">
              <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
              </svg>
            </button>

            {/* Right sidebar toggle */}
            <button
              onClick={() => setRightSidebarCollapsed(!rightSidebarCollapsed)}
              className="p-2 hover:bg-bg-secondary rounded-lg transition-colors"
              title={rightSidebarCollapsed ? "Mostrar panel derecho" : "Ocultar panel derecho"}
              aria-label="Toggle right sidebar"
            >
              <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                {rightSidebarCollapsed ? (
                  <path strokeLinecap="round" strokeLinejoin="round" d="M4 6h16M4 12h16M4 18h7" />
                ) : (
                  <path strokeLinecap="round" strokeLinejoin="round" d="M13 5l7 7-7 7M5 5l7 7-7 7" />
                )}
              </svg>
            </button>
          </div>
        </header>

        {/* Reminder Banner */}
        {reminders.length > 0 && !analysisPanel && !currentConversation && (
          <div className="reminder-banner px-6 py-3 flex items-center justify-between animate-slide-up">
            <div className="flex items-center gap-2">
              <span className="text-lg">🔔</span>
              <span className="text-sm font-medium">{reminders[0].message}</span>
            </div>
            <div className="flex gap-2">
              <button
                onClick={() => startPeriodicConversation(reminders[0].type)}
                className="btn-primary text-xs px-3 py-1"
              >
                Iniciar ahora
              </button>
              <button
                onClick={() => {
                  apiRequest(`/periodic/reminders/${reminders[0].id}/dismiss`, { method: "POST" }).catch(() => { });
                  setReminders((prev) => prev.filter((r) => r.id !== reminders[0].id));
                }}
                className="btn-ghost text-xs px-3 py-1"
              >
                Después
              </button>
            </div>
          </div>
        )}

        {/* Messages Area */}
        <section className="flex-1 overflow-y-auto px-6 py-6 space-y-4">
          {/* Welcome message for new chats */}
          {!currentConversation && messages.length === 1 && (
            <div className="flex items-center justify-center h-full">
              <div className="text-center max-w-md">
                <h2 className="text-4xl font-semibold mb-4 bg-gradient-to-r from-brand-600 to-brand-400 bg-clip-text text-transparent">
                  ¿te ayudo con tus tareas?
                </h2>
                <p className="text-base text-text-secondary">
                  Usá las categorías del panel derecho o escribí directamente tu consulta
                </p>
              </div>
            </div>
          )}
        {messages.map((message, index) => (
          <motion.div
            key={`${message.sender}-${index}`}
            className={`flex ${message.sender === "user" ? "justify-end" : "justify-start"}`}
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: index * 0.03, duration: 0.28 }}
          >
            <div className={message.sender === "user" ? "message-user" : "message-agent"}>
              {message.content}
              {/* Show attached files */}
              {message.files && message.files.length > 0 && (
                <div className="mt-2 flex flex-wrap gap-1">
                  {message.files.map((file, i) => (
                    <span key={i} className="text-xs bg-white/20 px-2 py-1 rounded">
                      📎 {file.name}
                    </span>
                  ))}
                </div>
              )}
            </div>
          </motion.div>
        ))}

        {loading && (
          <div className="flex justify-start">
            <div className="message-agent flex items-center gap-2">
              <div className="w-4 h-4 spinner" />
              <span className="text-sm opacity-70">Pensando...</span>
            </div>
          </div>
        )}

        <div ref={scrollRef} />
      </section>

      {/* Decision Info Panel - only for periodic conversations */}
      {lastDecision && (currentConversation?.type === 'weekly' || currentConversation?.type === 'monthly') && (
        <section className="px-6 py-4 border-t animate-slide-up" style={{ backgroundColor: "var(--bg-secondary)" }}>
          <div className="mx-auto">
            <h3 className="text-sm font-semibold text-brand-500 mb-3 flex items-center gap-2">
              <div className="w-2 h-2 rounded-full bg-brand-500 animate-pulse-soft" />
              Decisión detectada
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-sm">
              <div>
                <p className="text-xs uppercase tracking-wide mb-1 opacity-60">Regla</p>
                <p>{lastDecision.rule}</p>
              </div>
              {lastDecision.risk_if_no_action && (
                <div>
                  <p className="text-xs uppercase tracking-wide mb-1 opacity-60">Riesgo</p>
                  <p>{lastDecision.risk_if_no_action}</p>
                </div>
              )}
              {lastDecision.expected_benefit && (
                <div>
                  <p className="text-xs uppercase tracking-wide mb-1 opacity-60">Beneficio</p>
                  <p>{lastDecision.expected_benefit}</p>
                </div>
              )}
            </div>
          </div>
        </section>
      )}

      {/* Decision Cards (Type B) - only for periodic conversations */}
      {lastDecision?.decision_type === "B" && (currentConversation?.type === 'weekly' || currentConversation?.type === 'monthly') && (
        <section className="px-6 py-4 border-t" style={{ backgroundColor: "var(--bg-tertiary)" }}>
          <div className="mx-auto">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
              {/* Option 1 */}
              <button
                onClick={() => authorize(lastDecision.id, "opt1")}
                disabled={actionLoading}
                className="card card-hover text-left p-4 border-2 border-green-200 dark:border-green-800 hover:border-green-400 dark:hover:border-green-600 disabled:opacity-50"
              >
                <div className="flex items-center gap-2 mb-2">
                  <span className="w-6 h-6 rounded-full bg-green-100 dark:bg-green-900 text-green-600 dark:text-green-400 flex items-center justify-center text-sm font-bold">1</span>
                  <span className="font-semibold">{lastDecision.option_1?.title || "Opción 1"}</span>
                </div>
                <p className="text-sm opacity-80">{lastDecision.option_1?.action}</p>
                <p className="text-xs mt-2 text-green-600 dark:text-green-400">→ {lastDecision.option_1?.output}</p>
              </button>

              {/* Option 2 */}
              {lastDecision.option_2 && (
                <button
                  onClick={() => authorize(lastDecision.id, "opt2")}
                  disabled={actionLoading}
                  className="card card-hover text-left p-4 border-2 border-amber-200 dark:border-amber-800 hover:border-amber-400 dark:hover:border-amber-600 disabled:opacity-50"
                >
                  <div className="flex items-center gap-2 mb-2">
                    <span className="w-6 h-6 rounded-full bg-amber-100 dark:bg-amber-900 text-amber-600 dark:text-amber-400 flex items-center justify-center text-sm font-bold">2</span>
                    <span className="font-semibold">{lastDecision.option_2?.title || "Opción 2"}</span>
                  </div>
                  <p className="text-sm opacity-80">{lastDecision.option_2?.action}</p>
                  <p className="text-xs mt-2 text-amber-600 dark:text-amber-400">→ {lastDecision.option_2?.output}</p>
                </button>
              )}
            </div>
            <button
              onClick={() => authorize(lastDecision.id, "none")}
              disabled={actionLoading}
              className="btn-ghost w-full text-sm"
            >
              No hacer nada ahora
            </button>
          </div>
        </section>
      )}

        {/* Error Display */}
        {error && (
          <div className="mx-6 mb-4 p-4 rounded-xl bg-red-500/20 border border-red-500/50 text-red-700 dark:text-red-300">
            {error}
          </div>
        )}

        {/* Attached Files Preview */}
        {attachedFiles.length > 0 && (
          <div className="mx-6 mb-2 flex gap-2 flex-wrap">
            {attachedFiles.map((file, index) => (
              <div key={index} className="flex items-center gap-2 bg-brand-100 dark:bg-brand-900/30 text-brand-700 dark:text-brand-300 px-3 py-1 rounded-full text-sm">
                <span>📎 {file.name}</span>
                <button
                  onClick={() => removeFile(index)}
                  className="hover:text-red-500"
                >
                  ×
                </button>
              </div>
            ))}
          </div>
        )}

        {/* Input Area */}
        <footer className="px-6 py-4 border-t border-border-light dark:border-border-dark bg-bg-secondary">
          <div className="mx-auto flex gap-3 items-center">
            <FileUploadButton onFileSelect={handleFileSelect} disabled={loading} />
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyPress={handleKeyPress}
              className="chat-input flex-1"
              placeholder="hablemos de tu negocio..."
              disabled={loading}
            />
            <button
              onClick={() => sendMessage()}
              disabled={loading || !input.trim()}
              className="px-6 py-2.5 rounded-lg bg-brand-500 hover:bg-brand-600 text-white font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {loading ? (
                <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
              ) : (
                "Enviar →"
              )}
            </button>
          </div>
        </footer>
      </div>

      {/* Right Sidebar */}
      {!rightSidebarCollapsed && (
        <>
          <div
            className={`resize-handle ${resizingRef.current === 'right' ? 'active' : ''}`}
            onMouseDown={handleResizeStart('right')}
          />
          <RightSidebar
            periodicStatus={periodicStatus}
            onStartPeriodic={startPeriodicConversation}
            onCategorySelect={handleCategorySelect}
            hasWeeklyReminder={hasWeeklyReminder}
            hasMonthlyReminder={hasMonthlyReminder}
            loading={loading}
            collapsed={rightSidebarCollapsed}
            onToggle={() => setRightSidebarCollapsed(!rightSidebarCollapsed)}
            businessId={businessId}
            style={{ width: `${rightWidth}px` }}
          />
        </>
      )}

      {/* Overlays and modals */}
      {analysisPanel && (
        <PeriodicAnalysisPanel
          data={analysisPanel.data}
          type={analysisPanel.type}
          onClose={() => setAnalysisPanel(null)}
        />
      )}

      <EconomicWidget />

      {/* Mobile sidebar overlay */}
      {((!leftSidebarCollapsed || !rightSidebarCollapsed) && typeof window !== 'undefined' && window.innerWidth < 1024) && (
        <div
          className="sidebar-overlay"
          onClick={() => {
            setLeftSidebarCollapsed(true);
            setRightSidebarCollapsed(true);
          }}
        />
      )}
    </main>
  );
}
