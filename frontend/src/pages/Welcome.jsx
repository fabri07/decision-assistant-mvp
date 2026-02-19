import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import VektorLogo from '../components/VektorLogo';

export default function Welcome() {
  const navigate = useNavigate();

  return (
    <main
      className="relative min-h-screen flex items-center justify-center overflow-hidden px-4 sm:px-6"
      style={{
        background: 'linear-gradient(135deg, #F8FAFF 0%, #EBF0FA 40%, #E2E8F4 100%)',
      }}
    >
      {/* Geometric vector pattern background */}
      <div className="absolute inset-0 overflow-hidden pointer-events-none">
        <svg
          className="absolute w-full h-full"
          preserveAspectRatio="none"
          viewBox="0 0 1440 900"
          fill="none"
          xmlns="http://www.w3.org/2000/svg"
        >
          {/* Diagonal direction lines reinforcing the "Vektor" concept */}
          <line x1="0" y1="900" x2="600" y2="300" stroke="#1A365D" strokeOpacity="0.04" strokeWidth="1" />
          <line x1="200" y1="900" x2="800" y2="300" stroke="#1A365D" strokeOpacity="0.03" strokeWidth="1" />
          <line x1="400" y1="900" x2="1000" y2="300" stroke="#1A365D" strokeOpacity="0.04" strokeWidth="1" />
          <line x1="700" y1="900" x2="1300" y2="300" stroke="#1A365D" strokeOpacity="0.03" strokeWidth="1" />
          <line x1="1000" y1="900" x2="1440" y2="450" stroke="#1A365D" strokeOpacity="0.04" strokeWidth="1" />

          {/* Subtle geometric shapes */}
          <circle cx="1300" cy="150" r="180" fill="#3B82F6" fillOpacity="0.03" />
          <circle cx="100" cy="750" r="220" fill="#1A365D" fillOpacity="0.025" />
          <polygon points="720,0 780,0 740,80" fill="#3B82F6" fillOpacity="0.04" />
          <polygon points="1400,400 1440,400 1440,500 1380,480" fill="#2563EB" fillOpacity="0.03" />
        </svg>
      </div>

      {/* Main content card */}
      <motion.div
        className="relative z-10 w-full max-w-lg flex flex-col items-center text-center"
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.6, ease: [0.22, 1, 0.36, 1] }}
      >
        {/* Logo */}
        <motion.div
          initial={{ opacity: 0, scale: 0.92 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ delay: 0.1, duration: 0.5, ease: [0.22, 1, 0.36, 1] }}
          className="mb-6 sm:mb-8"
        >
          <VektorLogo className="w-[200px] sm:w-[260px] md:w-[300px] h-auto mx-auto" />
        </motion.div>

        {/* Divider line */}
        <motion.div
          initial={{ scaleX: 0 }}
          animate={{ scaleX: 1 }}
          transition={{ delay: 0.3, duration: 0.5, ease: 'easeOut' }}
          className="w-16 h-[2px] mb-6 sm:mb-8 origin-center"
          style={{ background: 'linear-gradient(90deg, #2563EB, #60A5FA)' }}
        />

        {/* Tagline */}
        <motion.p
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.4, duration: 0.5 }}
          className="text-base sm:text-lg md:text-xl font-semibold leading-relaxed mb-10 sm:mb-12 max-w-md px-2"
          style={{ color: '#1A365D' }}
        >
          Te ayudamos a tomar las mejores decisiones para tu negocio
        </motion.p>

        {/* CTA Button */}
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.55, duration: 0.4 }}
        >
          <button
            onClick={() => navigate('/login')}
            className="group relative inline-flex items-center justify-center font-semibold text-base sm:text-lg text-white px-10 sm:px-12 py-3 sm:py-3.5 overflow-hidden transition-all duration-300 ease-out focus:outline-none focus:ring-2 focus:ring-offset-2"
            style={{
              background: 'linear-gradient(135deg, #1A365D 0%, #2563EB 100%)',
              borderRadius: '8px',
              boxShadow: '0 4px 14px rgba(26, 54, 93, 0.25)',
              focusRingColor: '#2563EB',
            }}
            onMouseEnter={(e) => {
              e.currentTarget.style.boxShadow = '0 6px 20px rgba(37, 99, 235, 0.4)';
              e.currentTarget.style.transform = 'translateY(-2px)';
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.boxShadow = '0 4px 14px rgba(26, 54, 93, 0.25)';
              e.currentTarget.style.transform = 'translateY(0)';
            }}
            onMouseDown={(e) => {
              e.currentTarget.style.transform = 'translateY(0) scale(0.98)';
            }}
            onMouseUp={(e) => {
              e.currentTarget.style.transform = 'translateY(-2px)';
            }}
          >
            {/* Hover shimmer effect */}
            <span
              className="absolute inset-0 opacity-0 group-hover:opacity-100 transition-opacity duration-500"
              style={{
                background: 'linear-gradient(135deg, #2563EB 0%, #3B82F6 50%, #1A365D 100%)',
              }}
            />
            <span className="relative z-10 tracking-wide">Empezar</span>
          </button>
        </motion.div>
      </motion.div>
    </main>
  );
}
