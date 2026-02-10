import { useState } from "react";

/**
 * Panel de análisis periódico (semanal/mensual).
 * Se muestra como slide-down cuando el usuario clickea los botones del header.
 */
export default function PeriodicAnalysisPanel({ data, type, onClose, onDismissReminder }) {
    const [activeTab, setActiveTab] = useState("summary");

    if (!data) return null;

    const isWeekly = type === "weekly";
    const title = isWeekly ? "📊 Análisis Semanal" : "📈 Análisis Mensual";
    const period = `${data.period_start} → ${data.period_end}`;

    const metrics = data.summary?.metrics || {};
    const messages = data.summary?.messages || {};
    const trends = data.trends || {};
    const decisions = data.decisions || [];

    const fmtMoney = (val) => {
        if (val == null) return "—";
        return `$${Number(val).toLocaleString("es-AR")}`;
    };

    return (
        <section className="analysis-panel animate-slide-up" style={{ backgroundColor: "var(--bg-secondary)" }}>
            {/* Header */}
            <div className="flex items-center justify-between mb-4">
                <div>
                    <h3 className="text-lg font-bold flex items-center gap-2">
                        {title}
                        {data.cached && (
                            <span className="text-xs font-normal px-2 py-0.5 rounded-full" style={{ backgroundColor: "var(--bg-tertiary)", color: "var(--text-muted)" }}>
                                en caché
                            </span>
                        )}
                    </h3>
                    <p className="text-xs" style={{ color: "var(--text-muted)" }}>{period}</p>
                </div>
                <button
                    onClick={onClose}
                    className="btn-ghost text-sm px-3 py-1"
                    title="Cerrar panel"
                >
                    ✕
                </button>
            </div>

            {/* Tabs */}
            <div className="flex gap-1 mb-4 p-1 rounded-lg" style={{ backgroundColor: "var(--bg-tertiary)" }}>
                {["summary", "decisions", ...(isWeekly ? [] : ["trends"])].map((tab) => (
                    <button
                        key={tab}
                        onClick={() => setActiveTab(tab)}
                        className={`flex-1 px-3 py-1.5 rounded-md text-sm font-medium transition-all ${activeTab === tab
                                ? "shadow-sm"
                                : ""
                            }`}
                        style={{
                            backgroundColor: activeTab === tab ? "var(--bg-primary)" : "transparent",
                            color: activeTab === tab ? "var(--text-primary)" : "var(--text-muted)",
                        }}
                    >
                        {tab === "summary" ? "Resumen" : tab === "decisions" ? "Decisiones" : "Tendencias"}
                    </button>
                ))}
            </div>

            {/* Summary Tab */}
            {activeTab === "summary" && (
                <div className="space-y-3">
                    {/* KPI Cards */}
                    <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                        <KPICard
                            label="Ventas"
                            value={fmtMoney(metrics.total_sales)}
                            trend={trends.sales_change_pct || trends.sales_trend_pct}
                            icon="💰"
                        />
                        <KPICard
                            label="Gastos"
                            value={fmtMoney(metrics.total_expenses)}
                            trend={trends.expenses_change_pct}
                            icon="📉"
                            invertTrend
                        />
                        <KPICard
                            label="Compras"
                            value={fmtMoney(metrics.total_purchases)}
                            icon="📦"
                        />
                        <KPICard
                            label="Caja actual"
                            value={fmtMoney(data.summary?.cash_now)}
                            icon="🏦"
                        />
                    </div>

                    {/* Activity */}
                    <div className="card p-3">
                        <p className="text-xs font-semibold mb-2 opacity-60">ACTIVIDAD DEL PERÍODO</p>
                        <div className="flex gap-6 text-sm">
                            <span>💬 {messages.total || 0} mensajes</span>
                            <span>📝 {messages.user || 0} del usuario</span>
                            <span>📊 {metrics.weeks_with_data || 0} semanas con datos</span>
                        </div>
                    </div>

                    {/* Data Quality */}
                    <div className="flex items-center gap-2 text-sm px-1">
                        <span className="opacity-60">Calidad de datos:</span>
                        <div className="flex-1 h-2 rounded-full overflow-hidden" style={{ backgroundColor: "var(--bg-tertiary)" }}>
                            <div
                                className="h-full rounded-full transition-all"
                                style={{
                                    width: `${(data.summary?.data_quality || 0) * 100}%`,
                                    backgroundColor: (data.summary?.data_quality || 0) > 0.6 ? "#22c55e" : "#f59e0b",
                                }}
                            />
                        </div>
                        <span className="font-medium">{Math.round((data.summary?.data_quality || 0) * 100)}%</span>
                    </div>
                </div>
            )}

            {/* Decisions Tab */}
            {activeTab === "decisions" && (
                <div className="space-y-2 max-h-60 overflow-y-auto">
                    {decisions.length === 0 ? (
                        <p className="text-center py-6 text-sm" style={{ color: "var(--text-muted)" }}>
                            No hay decisiones en este período
                        </p>
                    ) : (
                        decisions.map((d, i) => (
                            <div key={d.id || i} className="card p-3 flex items-start gap-3">
                                <span className={`inline-flex items-center justify-center w-7 h-7 rounded-full text-xs font-bold shrink-0 ${d.priority === 1 ? "bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400"
                                        : d.priority === 2 ? "bg-amber-100 text-amber-700 dark:bg-amber-900/30 dark:text-amber-400"
                                            : "bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-400"
                                    }`}>
                                    P{d.priority}
                                </span>
                                <div className="flex-1 min-w-0">
                                    <p className="text-sm font-medium truncate">{d.rule || d.code}</p>
                                    <p className="text-xs truncate" style={{ color: "var(--text-muted)" }}>
                                        {d.diagnosis}
                                    </p>
                                </div>
                                <span className={`text-xs px-2 py-0.5 rounded-full shrink-0 ${d.status === "autorizado"
                                        ? "bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400"
                                        : "bg-gray-100 text-gray-600 dark:bg-gray-800 dark:text-gray-400"
                                    }`}>
                                    {d.status}
                                </span>
                            </div>
                        ))
                    )}
                </div>
            )}

            {/* Trends Tab (monthly only) */}
            {activeTab === "trends" && !isWeekly && (
                <div className="space-y-4">
                    {/* Weekly breakdown bars */}
                    {trends.weekly_breakdown && (
                        <div>
                            <p className="text-xs font-semibold mb-3 opacity-60">VENTAS POR SEMANA</p>
                            <div className="flex items-end gap-2 h-32">
                                {trends.weekly_breakdown.map((week, i) => {
                                    const maxSales = Math.max(
                                        ...trends.weekly_breakdown.map((w) => w.sales || 0)
                                    );
                                    const height = week.sales && maxSales
                                        ? Math.max((week.sales / maxSales) * 100, 8)
                                        : 8;
                                    return (
                                        <div key={i} className="flex-1 flex flex-col items-center gap-1">
                                            <span className="text-xs font-medium">
                                                {week.sales ? fmtMoney(week.sales) : "—"}
                                            </span>
                                            <div
                                                className="w-full rounded-t-md transition-all trend-bar"
                                                style={{ height: `${height}%` }}
                                            />
                                            <span className="text-xs" style={{ color: "var(--text-muted)" }}>
                                                S{week.week}
                                            </span>
                                        </div>
                                    );
                                })}
                            </div>
                        </div>
                    )}

                    {/* Decision stats */}
                    {trends.decision_stats && (
                        <div className="card p-3">
                            <p className="text-xs font-semibold mb-2 opacity-60">DECISIONES DEL MES</p>
                            <div className="grid grid-cols-3 gap-3 text-center text-sm">
                                <div>
                                    <p className="text-2xl font-bold">{trends.decision_stats.total}</p>
                                    <p className="text-xs" style={{ color: "var(--text-muted)" }}>Total</p>
                                </div>
                                <div>
                                    <p className="text-2xl font-bold text-green-500">{trends.decision_stats.authorized}</p>
                                    <p className="text-xs" style={{ color: "var(--text-muted)" }}>Autorizadas</p>
                                </div>
                                <div>
                                    <p className="text-2xl font-bold text-amber-500">{trends.decision_stats.pending}</p>
                                    <p className="text-xs" style={{ color: "var(--text-muted)" }}>Pendientes</p>
                                </div>
                            </div>
                        </div>
                    )}

                    {/* Monthly sales change */}
                    {trends.monthly_sales_change_pct !== undefined && (
                        <div className="card p-3 flex items-center gap-3">
                            <span className="text-2xl">{trends.monthly_sales_change_pct >= 0 ? "📈" : "📉"}</span>
                            <div>
                                <p className="text-sm font-medium">
                                    Ventas vs mes anterior:
                                    <span className={`ml-2 font-bold ${trends.monthly_sales_change_pct >= 0 ? "text-green-500" : "text-red-500"
                                        }`}>
                                        {trends.monthly_sales_change_pct > 0 ? "+" : ""}
                                        {trends.monthly_sales_change_pct}%
                                    </span>
                                </p>
                            </div>
                        </div>
                    )}
                </div>
            )}
        </section>
    );
}


/**
 * Tarjeta de KPI individual.
 */
function KPICard({ label, value, trend, icon, invertTrend = false }) {
    const trendColor = trend
        ? (invertTrend ? trend <= 0 : trend >= 0)
            ? "text-green-500"
            : "text-red-500"
        : "";

    return (
        <div className="card p-3 text-center">
            <span className="text-lg">{icon}</span>
            <p className="text-xs mt-1 font-medium" style={{ color: "var(--text-muted)" }}>
                {label}
            </p>
            <p className="text-base font-bold mt-0.5">{value}</p>
            {trend !== undefined && trend !== null && (
                <p className={`text-xs mt-0.5 font-medium ${trendColor}`}>
                    {trend > 0 ? "▲" : "▼"} {Math.abs(trend)}%
                </p>
            )}
        </div>
    );
}
