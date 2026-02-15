export default function FileTypeTooltip({ visible, onClose }) {
  const fileTypes = [
    { icon: "🖼️", label: "Imágenes", types: "PNG, JPG, GIF" },
    { icon: "📄", label: "Documentos", types: "PDF, DOC, DOCX" },
    { icon: "📊", label: "Hojas de cálculo", types: "XLS, XLSX, CSV" },
    { icon: "📝", label: "Texto", types: "TXT" },
  ];

  if (!visible) return null;

  return (
    <div className="file-tooltip">
      <div className="text-xs font-semibold mb-2 text-text-secondary">
        Archivos aceptados
      </div>
      {fileTypes.map((type, idx) => (
        <div key={idx} className="file-type-item">
          <span className="text-xl">{type.icon}</span>
          <div>
            <div className="text-sm font-medium">{type.label}</div>
            <div className="text-xs text-text-muted">{type.types}</div>
          </div>
        </div>
      ))}
    </div>
  );
}
