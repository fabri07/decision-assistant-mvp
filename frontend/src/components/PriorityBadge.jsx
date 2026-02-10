export default function PriorityBadge({ priority = 'caja' }) {
    const priorities = {
        caja: {
            label: 'Caja',
            color: 'text-priority-high',
            bg: 'bg-priority-high/10',
            border: 'border-priority-high/30',
            glow: 'shadow-neon-red'
        },
        operacion: {
            label: 'Operación',
            color: 'text-tron-cyan',
            bg: 'bg-tron-cyan/10',
            border: 'border-tron-cyan/30',
            glow: 'shadow-neon-cyan'
        },
        orden: {
            label: 'Orden',
            color: 'text-tron-blue',
            bg: 'bg-tron-blue/10',
            border: 'border-tron-blue/30',
            glow: 'shadow-neon-blue'
        },
        mejora: {
            label: 'Mejora',
            color: 'text-priority-medium',
            bg: 'bg-priority-medium/10',
            border: 'border-priority-medium/30',
            glow: 'shadow-neon-amber'
        },
    };

    const style = priorities[priority.toLowerCase()] || priorities.caja;

    return (
        <div className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-full border ${style.bg} ${style.border} ${style.glow}`}>
            <div className={`w-1.5 h-1.5 rounded-full ${style.color.replace('text-', 'bg-')} animate-glow-pulse`} />
            <span className={`text-xs font-semibold uppercase tracking-wide ${style.color}`}>
                {style.label}
            </span>
        </div>
    );
}
