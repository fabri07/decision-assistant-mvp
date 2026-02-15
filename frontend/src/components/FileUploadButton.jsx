import { useRef, useState } from "react";
import FileTypeTooltip from "./FileTypeTooltip";

export default function FileUploadButton({ onFileSelect, disabled }) {
    const fileInputRef = useRef(null);
    const [dragOver, setDragOver] = useState(false);
    const [showTooltip, setShowTooltip] = useState(false);
    const hoverTimeoutRef = useRef(null);

    const handleClick = () => {
        fileInputRef.current?.click();
    };

    const handleFileChange = (e) => {
        const files = Array.from(e.target.files || []);
        if (files.length > 0) {
            onFileSelect(files);
        }
        e.target.value = ""; // Reset to allow re-selecting same file
    };

    const handleDrop = (e) => {
        e.preventDefault();
        setDragOver(false);
        const files = Array.from(e.dataTransfer.files || []);
        if (files.length > 0) {
            onFileSelect(files);
        }
    };

    const handleDragOver = (e) => {
        e.preventDefault();
        setDragOver(true);
    };

    const handleDragLeave = () => {
        setDragOver(false);
    };

    const handleMouseEnter = () => {
        hoverTimeoutRef.current = setTimeout(() => {
            setShowTooltip(true);
        }, 500);
    };

    const handleMouseLeave = () => {
        if (hoverTimeoutRef.current) {
            clearTimeout(hoverTimeoutRef.current);
        }
        setShowTooltip(false);
    };

    return (
        <div className="relative">
            <button
                type="button"
                onClick={handleClick}
                onMouseEnter={handleMouseEnter}
                onMouseLeave={handleMouseLeave}
                disabled={disabled}
                onDrop={handleDrop}
                onDragOver={handleDragOver}
                onDragLeave={handleDragLeave}
                className={`file-upload-btn ${dragOver ? "bg-brand-100 dark:bg-brand-900/30" : ""} disabled:opacity-50`}
                aria-label="Adjuntar archivo"
            >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeWidth={2}
                        d="M12 4v16m8-8H4"
                    />
                </svg>
            </button>

            <input
                ref={fileInputRef}
                type="file"
                multiple
                onChange={handleFileChange}
                className="hidden"
                accept="image/*,.pdf,.doc,.docx,.xls,.xlsx,.txt,.csv"
            />

            <FileTypeTooltip visible={showTooltip} onClose={() => setShowTooltip(false)} />
        </div>
    );
}
