export default function Button({
    children,
    variant = 'primary',
    size = 'md',
    loading = false,
    disabled = false,
    className = '',
    ...props
}) {
    const baseStyles = 'font-semibold rounded-tron focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-offset-tron-black disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2';

    const variants = {
        primary: 'bg-tron-cyan text-tron-black hover:bg-tron-cyan-light shadow-neon-cyan hover:shadow-neon-cyan-lg focus:ring-tron-cyan',
        secondary: 'bg-transparent border-2 border-tron-cyan text-tron-cyan hover:bg-tron-cyan hover:text-tron-black shadow-glow hover:shadow-neon-cyan focus:ring-tron-cyan',
        blue: 'bg-tron-blue text-white hover:bg-tron-blue-light shadow-neon-blue hover:shadow-neon-blue-lg focus:ring-tron-blue',
        danger: 'bg-priority-high text-white hover:bg-red-500 shadow-neon-red focus:ring-priority-high',
        ghost: 'bg-transparent text-gray-300 hover:text-tron-cyan hover:bg-tron-gray focus:ring-tron-cyan',
    };

    const sizes = {
        sm: 'px-3 py-1.5 text-sm',
        md: 'px-5 py-2.5 text-sm',
        lg: 'px-6 py-3 text-base',
    };

    return (
        <button
            className={`${baseStyles} ${variants[variant]} ${sizes[size]} ${className}`}
            disabled={disabled || loading}
            {...props}
        >
            {loading && (
                <div className="w-4 h-4 spinner" />
            )}
            {children}
        </button>
    );
}
