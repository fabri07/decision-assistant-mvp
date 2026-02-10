import { useState } from 'react';

export default function Input({
    label,
    error,
    className = '',
    type = 'text',
    ...props
}) {
    const [isFocused, setIsFocused] = useState(false);
    const hasValue = props.value && props.value.length > 0;

    return (
        <div className={`relative ${className}`}>
            {label && (
                <label
                    className={`absolute left-3 transition-all duration-200 pointer-events-none ${isFocused || hasValue
                            ? '-top-2 text-xs bg-tron-black px-1 text-tron-cyan'
                            : 'top-3 text-sm text-gray-400'
                        }`}
                >
                    {label}
                </label>
            )}
            <input
                type={type}
                className={`w-full bg-tron-darker-blue border ${error
                        ? 'border-priority-high shadow-neon-red focus:border-priority-high focus:shadow-neon-red'
                        : 'border-tron-gray focus:border-tron-cyan focus:shadow-neon-cyan'
                    } rounded-tron px-4 py-3 text-gray-100 placeholder-gray-500 focus:outline-none transition-all duration-200 ${label ? 'pt-4' : ''
                    }`}
                onFocus={() => setIsFocused(true)}
                onBlur={() => setIsFocused(false)}
                {...props}
            />
            {error && (
                <p className="mt-1.5 text-xs text-priority-high">{error}</p>
            )}
        </div>
    );
}
