import { useEffect, useState } from "react";
import { AuthProvider, useAuth } from "./context/AuthContext";
import Welcome from "./pages/Welcome.jsx";
import Registro from "./pages/Registro.jsx";
import Verificacion from "./pages/Verificacion.jsx";
import LoginSecure from "./pages/LoginSecure.jsx";
import Chat from "./pages/Chat.jsx";
import { getStoredUser, logout as apiLogout } from "./api/client";

const STEPS = {
  welcome: "welcome",
  login: "login",
  registro: "registro",
  verificacion: "verificacion",
  chat: "chat"
};

function AppContent() {
  const [step, setStep] = useState(STEPS.welcome);
  const [user, setUser] = useState(null);

  // Para verificación
  const [pendingUserId, setPendingUserId] = useState(null);
  const [pendingEmail, setPendingEmail] = useState(null);

  // Initialize theme and check auth on mount
  useEffect(() => {
    const stored = localStorage.getItem("theme");
    const prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;

    if (stored === "dark" || (!stored && prefersDark)) {
      document.documentElement.classList.add("dark");
    } else {
      document.documentElement.classList.remove("dark");
    }

    // Check if user is already logged in
    const storedUser = getStoredUser();
    if (storedUser) {
      setUser(storedUser);
      setStep(STEPS.chat);
    }
  }, []);

  const handleStart = () => setStep(STEPS.login);

  const handleGoToRegistro = () => setStep(STEPS.registro);

  const handleGoToLogin = () => setStep(STEPS.login);

  const handleRegistroExitoso = (userId, email) => {
    setPendingUserId(userId);
    setPendingEmail(email);
    setStep(STEPS.verificacion);
  };

  const handleVerificacionCompleta = () => {
    setStep(STEPS.login);
  };

  const handleLogin = (userData) => {
    setUser(userData);
    setStep(STEPS.chat);
  };

  const handleLogout = async () => {
    await apiLogout();
    setUser(null);
    setStep(STEPS.welcome);
  };

  return (
    <div className="min-h-screen theme-transition">
      {step === STEPS.welcome && (
        <Welcome onStart={handleStart} />
      )}

      {step === STEPS.login && (
        <LoginSecure
          onLogin={handleLogin}
          onGoToRegistro={handleGoToRegistro}
        />
      )}

      {step === STEPS.registro && (
        <Registro
          onRegistroExitoso={handleRegistroExitoso}
          onBackToLogin={handleGoToLogin}
        />
      )}

      {step === STEPS.verificacion && (
        <Verificacion
          userId={pendingUserId}
          email={pendingEmail}
          onVerificacionCompleta={handleVerificacionCompleta}
          onBackToRegistro={() => setStep(STEPS.registro)}
        />
      )}

      {step === STEPS.chat && user && (
        <Chat
          userId={user.id}
          businessId={user.business_id}
          onBack={handleLogout}
        />
      )}
    </div>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <AppContent />
    </AuthProvider>
  );
}