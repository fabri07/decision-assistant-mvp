import { useState, useEffect } from "react";
import { apiRequest } from "../api/client";

export default function ConversationSearchModal({ businessId, onSelect, onClose }) {
    const [conversations, setConversations] = useState([]);
    const [loading, setLoading] = useState(true);
    const [search, setSearch] = useState("");

    useEffect(() => {
        apiRequest(`/conversations?business_id=${businessId}&limit=50`)
            .then((data) => {
                setConversations(data);
                setLoading(false);
            })
            .catch((err) => {
                console.error("Error fetching conversations", err);
                setLoading(false);
            });
    }, [businessId]);

    const filtered = conversations.filter((c) => {
        if (!search) return true;
        const term = search.toLowerCase();
        const date = new Date(c.created_at).toLocaleDateString();
        return (
            (c.title && c.title.toLowerCase().includes(term)) ||
            date.includes(term) ||
            (c.type && c.type.toLowerCase().includes(term))
        );
    });

    return (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm p-4 animate-fade-in">
            <div className="bg-white dark:bg-gray-800 rounded-xl shadow-2xl w-full max-w-lg overflow-hidden flex flex-col max-h-[80vh]">
                <div className="p-4 border-b dark:border-gray-700 flex items-center justify-between">
                    <h3 className="font-bold text-lg">Buscar Conversación</h3>
                    <button onClick={onClose} className="btn-ghost text-xl leading-none">
                        &times;
                    </button>
                </div>

                <div className="p-4 border-b dark:border-gray-700">
                    <input
                        type="text"
                        placeholder="Buscar por título o fecha..."
                        className="input w-full"
                        value={search}
                        onChange={(e) => setSearch(e.target.value)}
                        autoFocus
                    />
                </div>

                <div className="overflow-y-auto flex-1 p-2 space-y-2">
                    {loading ? (
                        <div className="flex justify-center py-8">
                            <span className="spinner w-6 h-6" />
                        </div>
                    ) : filtered.length === 0 ? (
                        <div className="text-center py-8 opacity-60">
                            No se encontraron conversaciones
                        </div>
                    ) : (
                        filtered.map((conv) => (
                            <button
                                key={conv.id}
                                onClick={() => onSelect(conv)}
                                className="w-full text-left p-3 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700 transition flex items-center gap-3"
                            >
                                <div
                                    className={`w-10 h-10 rounded-full flex items-center justify-center text-lg shrink-0 ${conv.type === "weekly"
                                            ? "bg-purple-100 text-purple-600 dark:bg-purple-900/30 dark:text-purple-400"
                                            : conv.type === "monthly"
                                                ? "bg-indigo-100 text-indigo-600 dark:bg-indigo-900/30 dark:text-indigo-400"
                                                : "bg-gray-100 text-gray-500 dark:bg-gray-700 dark:text-gray-400"
                                        }`}
                                >
                                    {conv.type === "weekly"
                                        ? "📅"
                                        : conv.type === "monthly"
                                            ? "📈"
                                            : "💬"}
                                </div>
                                <div className="flex-1 min-w-0">
                                    <p className="font-medium truncate">
                                        {conv.title || "Conversación sin título"}
                                    </p>
                                    <p className="text-xs opacity-60">
                                        {new Date(conv.created_at).toLocaleString()}
                                    </p>
                                </div>
                            </button>
                        ))
                    )}
                </div>
            </div>
        </div>
    );
}
