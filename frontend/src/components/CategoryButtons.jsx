const CATEGORIES = [
    // Categorías que requieren datos (pero son las más usadas)
    { id: "caja", label: "💰 Caja", message: "Necesito ayuda con la caja" },
    { id: "stock", label: "📦 Stock", message: "Tengo un problema con el stock" },
    { id: "precios", label: "💲 Precios", message: "Quiero analizar mis precios. Necesito revisar lista de precios, márgenes de ganancia bruto y neto, y rentabilidad por producto" },
    // Categorías que NO requieren datos previos
    { id: "atencion", label: "💬 Atención", message: "Quiero mejorar la atención al cliente" },
    { id: "marketing", label: "📣 Marketing", message: "Necesito ideas de marketing" },
];

export default function CategoryButtons({ onSelect, disabled, layout = "horizontal" }) {
    const gridClass = layout === "vertical"
        ? "grid grid-cols-2 gap-2"
        : "flex flex-wrap gap-2 justify-center";

    return (
        <div className={gridClass}>
            {CATEGORIES.map((cat) => (
                <button
                    key={cat.id}
                    onClick={() => onSelect(cat.message, cat.id)}
                    disabled={disabled}
                    className={`category-btn category-btn-${cat.id} ${
                        layout === "vertical" ? "w-full text-left justify-start" : ""
                    } disabled:opacity-50 disabled:cursor-not-allowed`}
                >
                    {cat.label}
                </button>
            ))}
        </div>
    );
}
