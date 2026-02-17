import { useEffect } from "react";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import { AuthProvider } from "./context/AuthContext";
import ProtectedRoute from "./components/ProtectedRoute";
import Welcome from "./pages/Welcome.jsx";
import Registro from "./pages/Registro.jsx";
import Verificacion from "./pages/Verificacion.jsx";
import LoginSecure from "./pages/LoginSecure.jsx";
import Chat from "./pages/Chat.jsx";
import AutomatizacionesPage from "./pages/AutomatizacionesPage.jsx";

function AppRoutes() {
  // Initialize theme on mount
  useEffect(() => {
    const stored = localStorage.getItem("theme");
    const prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;

    if (stored === "dark" || (!stored && prefersDark)) {
      document.documentElement.classList.add("dark");
    } else {
      document.documentElement.classList.remove("dark");
    }
  }, []);

  return (
    <div className="min-h-screen theme-transition">
      <Routes>
        <Route path="/" element={<Welcome />} />
        <Route path="/login" element={<LoginSecure />} />
        <Route path="/registro" element={<Registro />} />
        <Route path="/verificacion" element={<Verificacion />} />
        <Route path="/chat" element={
          <ProtectedRoute><Chat /></ProtectedRoute>
        } />
        <Route path="/automatizaciones" element={
          <ProtectedRoute><AutomatizacionesPage /></ProtectedRoute>
        } />
      </Routes>
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </BrowserRouter>
  );
}
