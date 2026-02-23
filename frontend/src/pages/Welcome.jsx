import { useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import VektorLogo from "../components/VektorLogo";

export default function Welcome() {
  const navigate = useNavigate();

  return (
    <main className="relative min-h-screen overflow-hidden bg-[#061231] text-white">
      <div
        className="absolute inset-0 opacity-35"
        style={{
          backgroundImage: "radial-gradient(circle at 1px 1px, rgba(148,163,184,.35) 1px, transparent 0)",
          backgroundSize: "40px 40px",
        }}
      />
      <div className="absolute inset-0 bg-[radial-gradient(circle_at_50%_30%,rgba(37,99,235,.25),transparent_55%)]" />

      <div className="relative z-10 min-h-screen flex flex-col items-center justify-center px-6 text-center">
        <motion.div
          initial={{ opacity: 0, scale: 0.94, y: 14 }}
          animate={{ opacity: 1, scale: 1, y: 0 }}
          transition={{ duration: 0.65, ease: "easeOut" }}
          className="mb-16"
        >
          <VektorLogo className="w-[300px] sm:w-[430px] md:w-[520px] lg:w-[560px] h-auto mx-auto" />
        </motion.div>

        <motion.button
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.25, duration: 0.45 }}
          onClick={() => navigate("/login")}
          className="px-12 py-4 rounded-2xl text-lg font-semibold bg-gradient-to-r from-sky-500 to-cyan-500 text-white shadow-lg shadow-sky-500/30 hover:scale-[1.02] transition-all"
        >
          Empezar
        </motion.button>

        <p className="mt-5 text-sm text-slate-400">Entrar</p>
      </div>
    </main>
  );
}
