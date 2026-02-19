export default function VektorLogo({ className = "", showText = true }) {
  return (
    <svg
      viewBox={showText ? "0 0 520 360" : "0 0 320 220"}
      className={className}
      role="img"
      aria-label="Vektor"
    >
      <defs>
        <linearGradient id="vektor-dark" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#12355F" />
          <stop offset="100%" stopColor="#071C3A" />
        </linearGradient>
        <linearGradient id="vektor-blue" x1="0%" y1="100%" x2="100%" y2="0%">
          <stop offset="0%" stopColor="#0B58B0" />
          <stop offset="100%" stopColor="#1AA0F2" />
        </linearGradient>
      </defs>

      <path d="M130 90 L210 190 L250 165 L180 70 Z" fill="url(#vektor-dark)" />
      <path d="M130 90 L250 210 L300 155 L250 165 L210 190 Z" fill="url(#vektor-dark)" />

      <path d="M290 150 L340 110 L360 114 L320 154 Z" fill="url(#vektor-blue)" />
      <path d="M340 110 L390 70 L410 74 L360 114 Z" fill="url(#vektor-blue)" />
      <path d="M388 72 L436 46 L414 116 L401 94 L374 93 Z" fill="url(#vektor-blue)" />

      {showText && (
        <text
          x="260"
          y="302"
          textAnchor="middle"
          fontSize="78"
          fontWeight="700"
          letterSpacing="2"
          fill="url(#vektor-dark)"
          fontFamily="Segoe UI, Arial, sans-serif"
        >
          VEKTOR
        </text>
      )}
    </svg>
  );
}
