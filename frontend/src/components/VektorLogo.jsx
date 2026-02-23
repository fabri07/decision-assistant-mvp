export default function VektorLogo({ className = "", showText = true }) {
  if (showText) {
    return (
      <img
        src="/vektor-logo.png"
        alt="Vektor"
        className={className}
        style={{ objectFit: "contain" }}
        loading="eager"
        decoding="async"
      />
    );
  }

  return (
    <svg
      viewBox="0 0 400 240"
      className={className}
      role="img"
      aria-label="Vektor icon"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
    >
      <defs>
        <linearGradient id="vk-navy" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#1A365D" />
          <stop offset="100%" stopColor="#12284A" />
        </linearGradient>
        <linearGradient id="vk-blue" x1="0%" y1="100%" x2="100%" y2="0%">
          <stop offset="0%" stopColor="#2563EB" />
          <stop offset="50%" stopColor="#3B82F6" />
          <stop offset="100%" stopColor="#60A5FA" />
        </linearGradient>
      </defs>

      <g transform="translate(100, 10)">
        <polygon points="32,52 72,120 96,104 68,56" fill="url(#vk-navy)" />
        <polygon points="90,118 96,116 122,145 152,108 172,112 174,130 126,195" fill="url(#vk-navy)" />
        <polygon points="148,102 180,60 198,62 172,104" fill="url(#vk-blue)" />
        <polygon points="176,107 206,72 224,73 200,106" fill="url(#vk-blue)" />
        <polygon points="218,68 248,42 264,32 252,88 240,68" fill="url(#vk-blue)" />
      </g>
    </svg>
  );
}
