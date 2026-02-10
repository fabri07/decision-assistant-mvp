const CATEGORIES = [
    // Categorías que requieren datos (pero son las más usadas)
    { id: "caja", label: "💰 Caja", message: "Necesito ayuda con la caja" },
    { id: "stock", label: "📦 Stock", message: "Tengo un problema con el stock" },
    { id: "precios", label: "💲 Precios", message: "Quiero revisar los precios" },
    // Categorías que NO requieren datos previos
    { id: "atencion", label: "💬 Atención", message: "Quiero mejorar la atención al cliente" },
    { id: "integraciones", label: "🔗 Integraciones", message: "Quiero conectar una herramienta" },
    { id: "marketing", label: "📣 Marketing", message: "Necesito ideas de marketing" },
];

export default function CategoryButtons({ onSelect, disabled }) {
    return (
        <div className="flex flex-wrap gap-2 justify-center">
            {CATEGORIES.map((cat) => (
                <button
                    key={cat.id}
                    onClick={() => onSelect(cat.message)}
                    disabled={disabled}
                    className={`category-btn category-btn-${cat.id} disabled:opacity-50 disabled:cursor-not-allowed`}
                >
                    {cat.label}
                </button>
            ))}
        </div>
    );
}
