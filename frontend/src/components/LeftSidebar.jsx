import { useState, useEffect } from "react";
import { apiRequest } from "../api/client.js";

const AUTOMATIONS = [
  {
    id: "gmail",
    icon: "📧",
    label: "Gmail",
    description: "Emails y adjuntos",
    status: "activo",
    tasks: ["Clasificación de emails", "Procesar facturas adjuntas", "Alertas de pagos pendientes"]
  },
  {
    id: "whatsapp",
    icon: "💬",
    label: "WhatsApp",
    description: "Mensajes y audio",
    status: "activo",
    tasks: ["Análisis de intención", "Transcripción de audios", "Detección de quejas"]
  },
  {
    id: "sheets",
    icon: "📊",
    label: "Google Sheets",
    description: "Datos financieros",
    status: "activo",
    tasks: ["KPIs automáticos", "Margen bruto", "Flujo de caja neto"]
  },
  {
    id: "pos",
    icon: "🛒",
    label: "Sistema POS",
    description: "Ventas e inventario",
    status: "activo",
    tasks: ["Clasificación ABC", "Stock muerto", "Horas pico", "Rotación"]
  },
  {
    id: "calendar",
    icon: "📅",
    label: "Google Calendar",
    description: "Eventos y agenda",
    status: "activo",
    tasks: ["Listar eventos", "Crear eventos", "Agenda del día"]
  },
  {
    id: "docs",
    icon: "📄",
    label: "Google Docs",
    description: "Documentos",
    status: "activo",
    tasks: ["Leer documentos", "Crear documentos"]
  },
  {
    id: "photos",
    icon: "📸",
    label: "Google Photos",
    description: "Fotos (lectura)",
    status: "activo",
    tasks: ["Listar álbumes", "Ver fotos"]
  },
  {
    id: "audio",
    icon: "🎙️",
    label: "Notas de audio",
    description: "Speech-to-text",
    status: "activo",
    tasks: ["Transcripción Whisper", "Detección tareas"]
  },
  {
    id: "ocr",
    icon: "📷",
    label: "Escaneo OCR",
    description: "Imágenes a texto",
    status: "activo",
    tasks: ["OCR tickets", "Listas de precios"]
  },
  {
    id: "scraper",
    icon: "🔍",
    label: "Monitor de precios",
    description: "Precios proveedores",
    status: "pendiente",
    tasks: ["Alertas de aumentos", "Alternativas más baratas"]
  },
  {
    id: "drive",
    icon: "📁",
    label: "Google Drive",
    description: "Archivos y docs",
    status: "pendiente",
    tasks: ["Procesar facturas PDF", "Escaneo de listas"]
  },
  {
    id: "mercadolibre",
    icon: "🛍️",
    label: "MercadoLibre",
    description: "Ventas y preguntas",
    status: "pendiente",
    tasks: ["Monitorear ventas", "Alertar preguntas", "Control de stock"]
  },
  {
    id: "bank",
    icon: "🏦",
    label: "Banco",
    description: "Movimientos y pagos",
    status: "pendiente",
    tasks: ["Detectar transferencias", "Conciliar pagos", "Alertas débitos"]
  },
  {
    id: "afip",
    icon: "📋",
    label: "AFIP",
    description: "Impuestos y facturas",
    status: "pendiente",
    tasks: ["Vencimientos impositivos", "Facturas electrónicas", "Retenciones"]
  },
  {
    id: "social",
    icon: "📱",
    label: "Instagram/Facebook",
    description: "Redes sociales",
    status: "pendiente",
    tasks: ["Mensajes DM", "Pedidos por redes", "Detección reclamos"]
  },
  {
    id: "telegram",
    icon: "✈️",
    label: "Telegram",
    description: "Bot de pedidos",
    status: "pendiente",
    tasks: ["Recibir pedidos", "Consultas de clientes"]
  },
  {
    id: "delivery",
    icon: "🛵",
    label: "Rappi/PedidosYa",
    description: "Pedidos delivery",
    status: "pendiente",
    tasks: ["Nuevos pedidos", "Cancelaciones", "Métricas delivery"]
  },
  {
    id: "expiry",
    icon: "⏰",
    label: "Vencimientos",
    description: "Productos perecederos",
    status: "pendiente",
    tasks: ["Alertas vencimiento", "Liquidación automática"]
  },
  {
    id: "competition",
    icon: "🏪",
    label: "Competencia",
    description: "Análisis de precios",
    status: "pendiente",
    tasks: ["Comparar precios", "Detectar oportunidades"]
  },
  {
    id: "demand",
    icon: "📈",
    label: "Predicción demanda",
    description: "ML forecasting",
    status: "pendiente",
    tasks: ["Pronóstico semanal", "Alertas quiebre stock"]
  },
  {
    id: "reports",
    icon: "📄",
    label: "Reportes PDF",
    description: "Resúmenes exportables",
    status: "pendiente",
    tasks: ["Reporte semanal", "Reporte mensual", "Reporte personalizado"]
  }
];

export default function LeftSidebar({
  businessId,
  currentConversation,
  onNewChat,
  onSelectConversation,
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
          <div className="space-y-1.5 animate-slide-up max-h-[40vh] overflow-y-auto pr-1">
            {AUTOMATIONS.map((item) => (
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
