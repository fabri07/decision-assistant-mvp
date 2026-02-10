import { useEffect, useMemo, useRef, useState } from "react";
import { apiRequest } from "../api/client.js";
import CategoryButtons from "../components/CategoryButtons";
import ThemeToggle from "../components/ThemeToggle";
import FileUploadButton from "../components/FileUploadButton";
import EconomicWidget from "../components/EconomicWidget";
import PeriodicAnalysisPanel from "../components/PeriodicAnalysisPanel";
import ConversationSearchModal from "../components/ConversationSearchModal";

export default function Chat({ userId, businessId, onBack }) {
  const [messages, setMessages] = useState([
    {
      sender: "agent",
      content: "Hola, contame qué situación querés resolver hoy. También podés usar los botones de abajo para ir directo a un tema."
    }
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [actionLoading, setActionLoading] = useState(false);
  const [error, setError] = useState(null);
  const [attachedFiles, setAttachedFiles] = useState([]);

  // Conversation state
  const [currentConversation, setCurrentConversation] = useState(null);
  const [searchOpen, setSearchOpen] = useState(false);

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
          content: "Hola, contame qué situación querés resolver hoy. También podés usar los botones de abajo para ir directo a un tema."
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

  const sendMessage = async (overrideText = null) => {
    const text = overrideText || input.trim();
    if (!text || loading) return;

    setError(null);
    const newMessage = { sender: "user", content: text, files: attachedFiles };
    setMessages((prev) => [...prev, newMessage]);
    setInput("");
    setAttachedFiles([]);
    setLoading(true);

    try {
      const data = await apiRequest("/chat", {
        method: "POST",
        body: JSON.stringify({
          user_id: userId,
          business_id: businessId,
          conversation_id: currentConversation?.id,
          message: text,
          channel: "web"
        })
      });

      setMessages((prev) => [
        ...prev,
        { sender: "agent", content: data.agent_message, decision: data.decision }
      ]);

      // If a new conversation was created on the fly (though we are not doing that logic yet, explicit start only)
      if (data.conversation_id && !currentConversation) {
        // Optional: set current conversation if backend created one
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

  const handleCategorySelect = (message) => {
    sendMessage(message);
  };

  const handleFileSelect = (files) => {
    setAttachedFiles((prev) => [...prev, ...files]);
  };

  const removeFile = (index) => {
    setAttachedFiles((prev) => prev.filter((_, i) => i !== index));
  };

  return (
    <main className="flex flex-col h-screen max-w-5xl mx-auto theme-transition">
      {/* Header */}
      <header className="flex items-center justify-between px-6 py-4 border-b">
        <div className="flex items-center gap-2">
          <button
            onClick={handleNewChat}
            className="btn-ghost text-sm font-medium flex items-center gap-1"
            title="Iniciar nuevo chat"
          >
            <span className="text-lg">+</span> Nuevo
          </button>
          <button
            onClick={() => setSearchOpen(true)}
            className="btn-ghost text-sm font-medium"
            title="Buscar conversaciones"
          >
            🔍 Buscar
          </button>
          <button className="btn-ghost text-sm font-medium opacity-60 cursor-not-allowed">
            ⚡ Tareas
          </button>
        </div>

        <div className="flex items-center gap-2">
          {/* Current Context Title */}
          {currentConversation && (
            <span className="text-xs font-semibold px-2 py-1 rounded bg-brand-100 dark:bg-brand-900/30 text-brand-700 dark:text-brand-300 mr-2">
              {currentConversation.title || "Conversación"}
            </span>
          )}

          {/* Periodic Buttons */}
          <button
            onClick={() => {
              startPeriodicConversation("weekly");
            }}
            disabled={loading || !periodicStatus.weekly_available}
            className={`btn-periodic btn-periodic-weekly text-sm ${currentConversation?.type === "weekly" ? "btn-periodic-active" : ""
              }`}
            title={periodicStatus.weekly_available ? "Iniciar decisión semanal" : "No disponible aún"}
          >
            {loading && currentConversation?.type === 'weekly' ? (
              <span className="w-3 h-3 spinner inline-block" />
            ) : (
              "📊 Decisión Semanal"
            )}
            {hasWeeklyReminder && <span className="reminder-badge" />}
          </button>

          <button
            onClick={() => {
              startPeriodicConversation("monthly");
            }}
            disabled={loading || !periodicStatus.monthly_available}
            className={`btn-periodic btn-periodic-monthly text-sm ${currentConversation?.type === "monthly" ? "btn-periodic-active" : ""
              }`}
            title={periodicStatus.monthly_available ? "Iniciar decisión mensual" : `Faltan ${4 - periodicStatus.weekly_count} semanas`}
          >
            {loading && currentConversation?.type === 'monthly' ? (
              <span className="w-3 h-3 spinner inline-block" />
            ) : (
              "📈 Decisión Mensual"
            )}
            {hasMonthlyReminder && <span className="reminder-badge" />}
          </button>

          <div className="w-px h-6 mx-1" style={{ backgroundColor: "var(--border-color)" }} />

          <ThemeToggle />
          <button
            onClick={onBack}
            className="btn-ghost text-sm"
          >
            Esc
          </button>
        </div>
      </header>

      {/* Search Modal */}
      {searchOpen && (
        <ConversationSearchModal
          businessId={businessId}
          onClose={() => setSearchOpen(false)}
          onSelect={(conv) => {
            setCurrentConversation(conv);
            setSearchOpen(false);
          }}
        />
      )}

      {/* Periodic Analysis Panel */}
      {analysisPanel && (
        <PeriodicAnalysisPanel
          data={analysisPanel.data}
          type={analysisPanel.type}
          onClose={() => setAnalysisPanel(null)}
        />
      )}

      {/* Reminder Banner */}
      {reminders.length > 0 && !analysisPanel && !currentConversation && (
        <div className="reminder-banner px-6 py-3 flex items-center justify-between animate-slide-up">
          <div className="flex items-center gap-2">
            <span className="text-lg">🔔</span>
            <span className="text-sm font-medium">{reminders[0].message}</span>
          </div>
          <div className="flex gap-2">
            <button
              // Redirect to the appropriate decision flow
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
        {messages.map((message, index) => (
          <div
            key={`${message.sender}-${index}`}
            className={`flex ${message.sender === "user" ? "justify-end" : "justify-start"} animate-slide-up`}
            style={{ animationDelay: `${index * 50}ms` }}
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
          </div>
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

      {/* Decision Info Panel (if exists) */}
      {lastDecision && (
        <section className="px-6 py-4 border-t animate-slide-up" style={{ backgroundColor: "var(--bg-secondary)" }}>
          <div className="max-w-3xl mx-auto">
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

      {/* Decision Cards (Type B) */}
      {lastDecision?.decision_type === "B" && (
        <section className="px-6 py-4 border-t" style={{ backgroundColor: "var(--bg-tertiary)" }}>
          <div className="max-w-3xl mx-auto">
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
        <div className="px-6 py-2 bg-red-50 dark:bg-red-900/20 border-t border-red-200 dark:border-red-800">
          <p className="text-sm text-red-600 dark:text-red-400 text-center">{error}</p>
        </div>
      )}

      {/* Category Quick Access */}
      {!currentConversation && messages.length <= 2 && (
        <div className="px-6 py-4 border-t">
          <p className="text-xs text-center mb-3 opacity-60">Acceso rápido por categoría:</p>
          <div className="flex justify-center">
            <CategoryButtons onSelect={handleCategorySelect} disabled={loading} />
          </div>
        </div>
      )}

      {/* Attached Files Preview */}
      {attachedFiles.length > 0 && (
        <div className="px-6 py-2 border-t flex flex-wrap gap-2" style={{ backgroundColor: "var(--bg-secondary)" }}>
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
      <footer className="px-6 py-4 border-t" style={{ backgroundColor: "var(--bg-secondary)" }}>
        <div className="max-w-3xl mx-auto flex gap-3 items-center">
          <FileUploadButton onFileSelect={handleFileSelect} disabled={loading} />
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyPress={handleKeyPress}
            className="chat-input flex-1"
            placeholder="Escribí tu mensaje..."
            disabled={loading}
          />
          <button
            onClick={() => sendMessage()}
            disabled={loading || !input.trim()}
            className="btn-primary px-6 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {loading ? (
              <div className="w-4 h-4 spinner" />
            ) : (
              <span>Enviar →</span>
            )}
          </button>
        </div>
      </footer>

      {/* Economic Widget (corner) */}
      <EconomicWidget />
    </main>
  );
}