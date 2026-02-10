import { useEffect, useState } from "react";
import { apiRequest } from "../api/client.js";

export default function EconomicWidget() {
    const [expanded, setExpanded] = useState(false);
    const [data, setData] = useState(null);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        fetchEconomicData();
    }, []);

    async function fetchEconomicData() {
        try {
            const result = await apiRequest("/economic/all", { method: "GET" });
            setData(result);
        } catch (error) {
            console.error("Error fetching economic data:", error);
        } finally {
            setLoading(false);
        }
    }

    if (loading || !data) {
        return (
            <div className="economic-widget">
                <div className="economic-widget-collapsed">
                    <div className="w-4 h-4 spinner" />
                </div>
            </div>
        );
    }

    const inflation = data.summary?.inflation_monthly;
    const dollarBlue = data.summary?.dollar_blue_venta;

    if (!expanded) {
        return (
            <div className="economic-widget">
                <div
                    className="economic-widget-collapsed flex items-center gap-3"
                    onClick={() => setExpanded(true)}
                >
                    <span className="text-xs font-medium text-text-muted dark:text-text-muted-dark">
                        📊
                    </span>
                    <span className="text-sm font-semibold">
                        ${dollarBlue ? dollarBlue.toLocaleString() : "-"}
                    </span>
                    <span className="text-xs text-text-muted dark:text-text-muted-dark">
                        Blue
                    </span>
                </div>
            </div>
        );
    }

    return (
        <div className="economic-widget">
            <div className="economic-widget-expanded">
                {/* Header */}
                <div className="flex items-center justify-between mb-4">
                    <h4 className="text-sm font-semibold">Datos Económicos</h4>
                    <button
                        onClick={() => setExpanded(false)}
                        className="p-1 rounded hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors"
                    >
                        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                        </svg>
                    </button>
                </div>

                {/* Content */}
                <div className="space-y-3">
                    {/* Dólar Blue */}
                    <div className="flex items-center justify-between">
                        <div className="flex items-center gap-2">
                            <span className="text-lg">💵</span>
                            <span className="text-sm font-medium">Dólar Blue</span>
                        </div>
                        <div className="text-right">
                            <span className="text-lg font-bold text-green-600 dark:text-green-400">
                                ${dollarBlue ? dollarBlue.toLocaleString() : "-"}
                            </span>
                            <p className="text-xs text-text-muted dark:text-text-muted-dark">Venta</p>
                        </div>
                    </div>

                    {/* Dólar Oficial */}
                    {data.dollar?.oficial && (
                        <div className="flex items-center justify-between">
                            <div className="flex items-center gap-2">
                                <span className="text-lg">🏦</span>
                                <span className="text-sm font-medium">Dólar Oficial</span>
                            </div>
                            <div className="text-right">
                                <span className="text-lg font-bold">
                                    ${data.dollar.oficial.venta?.toLocaleString() || "-"}
                                </span>
                                <p className="text-xs text-text-muted dark:text-text-muted-dark">Venta</p>
                            </div>
                        </div>
                    )}

                    {/* Inflación */}
                    <div className="flex items-center justify-between">
                        <div className="flex items-center gap-2">
                            <span className="text-lg">📈</span>
                            <span className="text-sm font-medium">Inflación</span>
                        </div>
                        <div className="text-right">
                            <span className="text-lg font-bold text-amber-600 dark:text-amber-400">
                                {inflation ? `${inflation}%` : "-"}
                            </span>
                            <p className="text-xs text-text-muted dark:text-text-muted-dark">Mensual</p>
                        </div>
                    </div>
                </div>

                {/* Footer */}
                <div className="mt-4 pt-3 border-t border-border-light dark:border-border-dark">
                    <p className="text-xs text-text-muted dark:text-text-muted-dark text-center">
                        Fuente: {data.dollar?.source || "API Argentina"}
                    </p>
                </div>
            </div>
        </div>
    );
}
