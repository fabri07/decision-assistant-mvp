import { useNavigate } from 'react-router-dom';
import ThemeToggle from '../components/ThemeToggle';
import { motion } from 'framer-motion';
import VektorLogo from '../components/VektorLogo';

export default function Welcome() {
  const navigate = useNavigate();

  return (
    <main className="relative min-h-screen flex items-center justify-center overflow-hidden px-6">
      {/* Theme toggle in corner */}
      <div className="absolute top-4 right-4 z-20">
        <ThemeToggle />
      </div>

      {/* Subtle background pattern */}
      <div className="absolute inset-0">
        <div
          className="absolute inset-0 opacity-5 dark:opacity-10"
          style={{
            backgroundImage: `radial-gradient(circle at 1px 1px, currentColor 1px, transparent 0)`,
            backgroundSize: '40px 40px'
          }}
        />
      </div>

      {/* Main content */}
      <motion.div
        className="relative z-10 text-center max-w-2xl"
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.45, ease: 'easeOut' }}
      >
        {/* Logo/Title */}
        <div className="mb-8 flex flex-col items-center">
          <VektorLogo className="w-[240px] sm:w-[300px] md:w-[360px] h-auto" />
          <h1 className="text-4xl md:text-5xl font-bold mt-2 mb-3">
            <span className="bg-gradient-to-r from-brand-500 to-brand-600 bg-clip-text text-transparent">
              Asistente Operativo
            </span>
          </h1>
          <div className="h-1 w-40 mx-auto bg-gradient-to-r from-transparent via-brand-500 to-transparent rounded-full" />
        </div>

        {/* Subtitle */}
        <p className="text-xl md:text-2xl mb-4 font-light opacity-80">Decisiones inteligentes para tu negocio</p>

        <p className="text-sm md:text-base opacity-60 mb-12 max-w-lg mx-auto">
          Tu asistente personal que te ayuda a tomar las mejores decisiones sobre caja, stock, precios y operacion.
        </p>

        {/* CTA Button */}
        <div className="flex flex-col items-center gap-4">
          <button
            onClick={() => navigate('/login')}
            className="btn-primary text-lg px-12 py-4 shadow-soft-lg hover:shadow-brand transition-all duration-200"
          >
            Empezar
          </button>

          <p className="text-xs opacity-50">Simple, rapido y pensado para vos</p>
        </div>

        {/* Feature highlights */}
        <div className="mt-16 grid grid-cols-2 md:grid-cols-4 gap-4 text-center">
          {[
            { icon: '$', label: 'Control de Caja' },
            { icon: '[]', label: 'Gestion de Stock' },
            { icon: '!', label: 'Decisiones Claras' },
            { icon: '+', label: 'Respuestas Rapidas' }
          ].map((feature, idx) => (
            <motion.div
              key={idx}
              className="card p-4"
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: idx * 0.08, duration: 0.35 }}
            >
              <div className="text-2xl mb-2">{feature.icon}</div>
              <p className="text-xs opacity-60">{feature.label}</p>
            </motion.div>
          ))}
        </div>
      </motion.div>
    </main>
  );
}
