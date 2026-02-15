import { useState, useEffect } from "react";

export default function DailyDataSummary({ businessId }) {
  const [expanded, setExpanded] = useState(true);
  const [data] = useState({
    sales_today: 45000,
    sales_change: 15,
    orders_count: 23,
    inventory_alerts: 2
  });

  useEffect(() => {
    const stored = localStorage.getItem('dailySummaryExpanded');
    if (stored !== null) setExpanded(stored === 'true');
  }, []);

  const toggleExpanded = () => {
    const newState = !expanded;
    setExpanded(newState);
    localStorage.setItem('dailySummaryExpanded', newState);
  };

  return (
    <div className="px-4 py-3 border-b border-border-light dark:border-border-dark">
      <button
        onClick={toggleExpanded}
        className="w-full flex items-center justify-between text-left hover:opacity-75 transition-opacity"
      >
        <div className="flex items-center gap-2">
          <span className="text-lg">📊</span>
          <span className="text-sm font-semibold">Resumen diario</span>
        </div>
        <span className="text-xs">{expanded ? '▼' : '▶'}</span>
      </button>

      {expanded && (
        <div className="mt-3 space-y-2 animate-slide-up">
          <div className="grid grid-cols-2 gap-2">
            <div className="metric-card">
              <div className="metric-label">Ventas hoy</div>
              <div className="metric-value">${(data.sales_today / 1000).toFixed(0)}k</div>
              <div className={`metric-change ${data.sales_change >= 0 ? 'positive' : 'negative'}`}>
                {data.sales_change >= 0 ? '↑' : '↓'} {Math.abs(data.sales_change)}%
              </div>
            </div>
            <div className="metric-card">
              <div className="metric-label">Pedidos</div>
              <div className="metric-value">{data.orders_count}</div>
              <div className="metric-change positive">↑ 3</div>
            </div>
          </div>
          <div className="metric-card">
            <div className="metric-label">Alertas de stock</div>
            <div className="metric-value">{data.inventory_alerts}</div>
            <div className="text-xs text-text-muted mt-1">
              {data.inventory_alerts} producto{data.inventory_alerts !== 1 ? 's' : ''} con stock bajo
            </div>
          </div>
          <div className="p-2 rounded-lg bg-bg-tertiary text-xs text-text-secondary">
            📈 Ventas +{data.sales_change}% vs ayer. {data.inventory_alerts > 0 ? `Revisá el stock de ${data.inventory_alerts} productos.` : 'Todo en orden.'}
          </div>
        </div>
      )}
    </div>
  );
}
