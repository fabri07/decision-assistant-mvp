import Button from './Button';

export default function DecisionCard({
    priority,
    action,
    output,
    onExecute,
    loading = false
}) {
    const isPriority1 = priority === 1;

    const styles = isPriority1
        ? {
            container: 'bg-gradient-to-br from-priority-high/10 to-priority-high/5 border-priority-high/30',
            title: 'text-priority-high',
            glow: 'shadow-neon-red',
        }
        : {
            container: 'bg-gradient-to-br from-priority-medium/10 to-priority-medium/5 border-priority-medium/30',
            title: 'text-priority-medium',
            glow: 'shadow-neon-amber',
        };

    if (!action && !output) return null;

    return (
        <div className={`rounded-tron border ${styles.container} ${styles.glow} p-5 animate-slide-up`}>
            <div className="flex items-center gap-2 mb-3">
                <div className={`w-2 h-2 rounded-full ${isPriority1 ? 'bg-priority-high' : 'bg-priority-medium'} animate-glow-pulse`} />
                <h3 className={`text-sm font-bold uppercase tracking-wide ${styles.title}`}>
                    Prioridad {priority}
                </h3>
            </div>

            {action && (
                <div className="mb-2">
                    <p className="text-xs text-gray-400 uppercase tracking-wide mb-1">Acción</p>
                    <p className="text-sm font-medium text-gray-100">{action}</p>
                </div>
            )}

            {output && (
                <div className="mb-4">
                    <p className="text-xs text-gray-400 uppercase tracking-wide mb-1">Resultado esperado</p>
                    <p className="text-sm text-gray-300">{output}</p>
                </div>
            )}

            <Button
                variant={isPriority1 ? 'danger' : 'blue'}
                size="md"
                onClick={onExecute}
                loading={loading}
                className="w-full"
            >
                {loading ? 'Ejecutando...' : `Ejecutar prioridad ${priority}`}
            </Button>
        </div>
    );
}
