import { useState, useEffect } from "react";
import { apiRequest } from "../api/client.js";
import { AUTOMATIONS } from "../data/automations.js";

const PREVIEW_COUNT = 5;

// Sort: activos first, then pendientes
const sortedAutomations = [...AUTOMATIONS].sort((a, b) =>
  a.status === 'activo' && b.status !== 'activo' ? -1 :
  b.status === 'activo' && a.status !== 'activo' ? 1 : 0
);
const previewAutomations = sortedAutomations.slice(0, PREVIEW_COUNT);
const remainingCount = AUTOMATIONS.length - PREVIEW_COUNT;

export default function LeftSidebar({
  businessId,
  currentConversation,
  onNewChat,
  onSelectConversation,
  onOpenAutomatizaciones,
  collapsed,
  onToggle,
  style
}) {
  const [conversations, setConversations] = useState([]);
  const [searchTerm, setSearchTerm] = useState("");
  const [loading, setLoading] = useState(true);
  const [automationsExpanded, setAutomationsExpanded] = useState(false);

  useEffect(() => {
    fetchConversations();
  }, [businessId, currentConversation?.id]);

  const fetchConversations = async () => {
    try {
      setLoading(true);
      const data = await apiRequest(`/conversations?business_id=${businessId}&limit=50`);
      setConversations(Array.isArray(data) ? data : (data.conversations || []));
    } catch (err) {
      console.error("Error fetching conversations:", err);
    } finally {
      setLoading(false);
    }
  };

  const filteredConversations = conversations.filter(conv =>
    conv.title?.toLowerCase().includes(searchTerm.toLowerCase())
  );

  const groupByDate = (convs) => {
    const today = new Date();
    const yesterday = new Date(today);
    yesterday.setDate(yesterday.getDate() - 1);
    const lastWeek = new Date(today);
    lastWeek.setDate(lastWeek.getDate() - 7);

    const groups = {
      today: [],
      yesterday: [],
      lastWeek: [],
      older: []
    };

    convs.forEach(conv => {
      const convDate = new Date(conv.created_at);
      if (convDate.toDateString() === today.toDateString()) {
        groups.today.push(conv);
      } else if (convDate.toDateString() === yesterday.toDateString()) {
        groups.yesterday.push(conv);
      } else if (convDate > lastWeek) {
        groups.lastWeek.push(conv);
      } else {
        groups.older.push(conv);
      }
    });

    return groups;
  };

  const grouped = groupByDate(filteredConversations);

  const renderGroup = (title, convs) => {
    if (convs.length === 0) return null;

    return (
      <div key={title} className="mb-4">
        <div className="px-4 py-2 text-xs font-semibold text-text-muted uppercase">
          {title}
        </div>
        {convs.map(conv => (
          <button
            key={conv.id}
            onClick={() => onSelectConversation(conv)}
            className={`conversation-item w-full ${
              currentConversation?.id === conv.id ? 'conversation-item-active' : ''
            }`}
          >
            <span className="text-sm">
              {conv.type === 'weekly' ? '📅' : conv.type === 'monthly' ? '📈' : '💬'}
            </span>
            <div className="conversation-title">{conv.title || 'Conversación sin título'}</div>
          </button>
        ))}
      </div>
    );
  };

  return (
    <aside className={`sidebar-left ${collapsed ? 'sidebar-collapsed' : ''}`} style={style}>
      {/* Header */}
      <div className="p-4 border-b border-border-light dark:border-border-dark">
        <button
          onClick={onNewChat}
          className="w-full py-2.5 px-4 rounded-lg bg-brand-500 hover:bg-brand-600 text-white font-medium transition-colors flex items-center justify-center gap-2"
        >
          <span className="text-lg">+</span>
          <span>Nueva conversación</span>
        </button>
      </div>

      {/* Search */}
      <div className="p-4">
        <input
          type="text"
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
          placeholder="Buscar conversaciones..."
          className="w-full px-3 py-2 rounded-lg bg-bg-tertiary border border-border-light dark:border-border-dark text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
        />
      </div>

      {/* Automatizaciones */}
      <div className="px-4 pb-3 border-b border-border-light dark:border-border-dark">
        <button
          onClick={() => setAutomationsExpanded(!automationsExpanded)}
          className="w-full flex items-center justify-between text-left hover:opacity-75 transition-opacity mb-2"
        >
          <div className="flex items-center gap-2">
            <span className="text-sm">⚡</span>
            <span className="text-xs font-semibold text-text-muted uppercase tracking-wider">Automatizaciones</span>
          </div>
          <span className="text-xs text-text-muted">{automationsExpanded ? '▼' : '▶'}</span>
        </button>

        {automationsExpanded && (
          <div className="space-y-1.5 animate-slide-up">
            {previewAutomations.map((item) => (
              <div
                key={item.id}
                className="p-2 rounded-lg border border-border-light dark:border-border-dark hover:bg-bg-tertiary transition-colors cursor-default"
              >
                <div className="flex items-center justify-between mb-0.5">
                  <div className="flex items-center gap-1.5">
                    <span className="text-sm">{item.icon}</span>
                    <span className="text-xs font-medium">{item.label}</span>
                  </div>
                  <span className={`text-[9px] px-1.5 py-0.5 rounded-full font-medium ${
                    item.status === 'activo'
                      ? 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400'
                      : 'bg-amber-100 text-amber-700 dark:bg-amber-900/30 dark:text-amber-400'
                  }`}>
                    {item.status === 'activo' ? 'Activo' : 'Pendiente'}
                  </span>
                </div>
                <div className="flex flex-wrap gap-0.5">
                  {item.tasks.map((task, idx) => (
                    <span
                      key={idx}
                      className="text-[9px] px-1 py-0.5 rounded bg-bg-tertiary text-text-secondary"
                    >
                      {task}
                    </span>
                  ))}
                </div>
              </div>
            ))}

            {/* Link to full automations page */}
            <button
              onClick={onOpenAutomatizaciones}
              className="w-full py-2 px-3 rounded-lg text-xs font-medium text-brand-500 hover:text-brand-600 hover:bg-bg-tertiary transition-colors text-left flex items-center gap-1.5"
            >
              <span>🔗</span>
              <span>Más automatizaciones... ({remainingCount} más)</span>
            </button>
          </div>
        )}
      </div>

      {/* Conversations List */}
      <div className="flex-1 overflow-y-auto py-2">
        {loading ? (
          <div className="px-4 py-8 text-center text-sm text-text-muted">
            Cargando conversaciones...
          </div>
        ) : filteredConversations.length === 0 ? (
          <div className="px-4 py-8 text-center text-sm text-text-muted">
            {searchTerm ? 'No se encontraron conversaciones' : 'No hay conversaciones aún'}
          </div>
        ) : (
          <>
            {renderGroup('Hoy', grouped.today)}
            {renderGroup('Ayer', grouped.yesterday)}
            {renderGroup('Últimos 7 días', grouped.lastWeek)}
            {renderGroup('Más antiguas', grouped.older)}
          </>
        )}
      </div>

      {/* Toggle button for mobile */}
      <button
        onClick={onToggle}
        className="lg:hidden absolute top-4 right-4 p-2 rounded-lg bg-bg-tertiary hover:bg-bg-primary transition-colors"
      >
        ✕
      </button>
    </aside>
  );
}
