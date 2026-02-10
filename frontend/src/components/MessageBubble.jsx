export default function MessageBubble({ message, sender, index }) {
    const isUser = sender === 'user';

    return (
        <div
            className={`flex ${isUser ? 'justify-end' : 'justify-start'} animate-fade-in`}
            style={{ animationDelay: `${index * 50}ms` }}
        >
            <div
                className={`max-w-xs sm:max-w-md lg:max-w-lg px-4 py-3 rounded-tron ${isUser
                        ? 'bg-gradient-to-br from-tron-blue to-tron-cyan text-white shadow-neon-blue animate-slide-in-right'
                        : 'bg-tron-darker-blue border border-tron-gray text-gray-100 shadow-lg animate-slide-in-left'
                    }`}
            >
                <p className="text-sm leading-relaxed whitespace-pre-wrap">{message}</p>
            </div>
        </div>
    );
}
