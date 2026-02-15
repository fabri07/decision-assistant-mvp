import CategoryButtons from "./CategoryButtons";
import DailyDataSummary from "./DailyDataSummary";

export default function RightSidebar({
  periodicStatus,
  onStartPeriodic,
  onCategorySelect,
  onOpenIntegraciones,
  hasWeeklyReminder,
  hasMonthlyReminder,
  loading,
  collapsed,
  onToggle,
  businessId,
  style
}) {
  return (
    <aside className={`sidebar-right ${collapsed ? 'sidebar-collapsed' : ''}`} style={style}>
      {/* Periodic Buttons Section */}
      <div className="space-y-3 mb-8">
        <h3 className="text-xs font-semibold text-text-muted uppercase tracking-wider mb-3">
          Decisiones periódicas
        </h3>

        <button
          onClick={() => onStartPeriodic('weekly')}
          disabled={!periodicStatus.weekly_available || loading}
          className="w-full py-3 px-4 rounded-xl bg-gradient-to-r from-blue-500 to-cyan-500 hover:from-blue-600 hover:to-cyan-600 text-white font-semibold transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-between"
        >
          <span className="flex items-center gap-2">
            <span className="text-xl">📊</span>
            <span>Decisión Semanal</span>
          </span>
          {hasWeeklyReminder && (
            <span className="w-2 h-2 rounded-full bg-red-400 animate-pulse-soft" />
          )}
        </button>

        <button
          onClick={() => onStartPeriodic('monthly')}
          disabled={!periodicStatus.monthly_available || loading}
          className="w-full py-3 px-4 rounded-xl bg-gradient-to-r from-purple-500 to-pink-500 hover:from-purple-600 hover:to-pink-600 text-white font-semibold transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-between"
        >
          <span className="flex items-center gap-2">
            <span className="text-xl">📈</span>
            <span>Decisión Mensual</span>
          </span>
          {hasMonthlyReminder && (
            <span className="w-2 h-2 rounded-full bg-red-400 animate-pulse-soft" />
          )}
        </button>
      </div>

      {/* Daily Summary */}
      <div className="mb-8 -mx-1.5">
        <DailyDataSummary businessId={businessId} />
      </div>

      {/* Category Quick Access */}
      <div>
        <h3 className="text-xs font-semibold text-text-muted uppercase tracking-wider mb-3">
          Acceso rápido por categoría
        </h3>
        <CategoryButtons
          onSelect={onCategorySelect}
          disabled={loading}
          layout="vertical"
        />
      </div>

      {/* Integraciones Link */}
      {onOpenIntegraciones && (
        <div className="mt-6">
          <button
            onClick={onOpenIntegraciones}
            className="w-full py-2.5 px-4 rounded-xl border border-border-light dark:border-border-dark hover:bg-bg-tertiary transition-colors flex items-center justify-center gap-2 text-sm font-medium"
          >
            <span>🔗</span>
            <span>Gestionar integraciones</span>
          </button>
        </div>
      )}

      {/* Toggle button for mobile */}
      <button
        onClick={onToggle}
        className="lg:hidden absolute top-4 left-4 p-2 rounded-lg bg-bg-tertiary hover:bg-bg-primary transition-colors"
      >
        ✕
      </button>
    </aside>
  );
}
