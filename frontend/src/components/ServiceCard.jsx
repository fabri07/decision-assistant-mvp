export default function ServiceCard({ integration, onConnect, onDisconnect }) {
  const { provider, name, icon, status, connected_at } = integration;

  const statusConfig = {
    connected: { label: "Conectado", color: "bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400" },
    disconnected: { label: "Desconectado", color: "bg-gray-100 text-gray-600 dark:bg-gray-800 dark:text-gray-400" },
    pending: { label: "Pendiente", color: "bg-amber-100 text-amber-700 dark:bg-amber-900/30 dark:text-amber-400" },
    expired: { label: "Expirado", color: "bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400" },
    revoked: { label: "Revocado", color: "bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400" },
  };

  const cfg = statusConfig[status] || statusConfig.disconnected;
  const isConnected = status === "connected";

  return (
    <div className="p-4 rounded-xl border border-border-light dark:border-border-dark bg-bg-secondary hover:shadow-md transition-shadow">
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <span className="text-2xl">{icon}</span>
          <div>
            <h3 className="text-sm font-medium">{name}</h3>
            <span className={`text-[10px] px-1.5 py-0.5 rounded-full font-medium ${cfg.color}`}>
              {cfg.label}
            </span>
          </div>
        </div>
        {isConnected && <span className="text-green-500 text-lg">🔒</span>}
      </div>

      {connected_at && (
        <p className="text-[10px] text-text-muted mb-3">
          Conectado: {new Date(connected_at).toLocaleDateString("es-AR")}
        </p>
      )}

      <button
        onClick={isConnected ? onDisconnect : onConnect}
        className={`w-full py-2 px-3 rounded-lg text-sm font-medium transition-colors ${
          isConnected
            ? "border border-red-300 text-red-600 hover:bg-red-50 dark:border-red-800 dark:text-red-400 dark:hover:bg-red-900/20"
            : "bg-brand-500 hover:bg-brand-600 text-white"
        }`}
      >
        {isConnected ? "Desconectar" : "Conectar"}
      </button>
    </div>
  );
}
