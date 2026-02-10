import { useState } from "react";
import { apiRequest } from "../api/client.js";
import ThemeToggle from "../components/ThemeToggle";

export default function Login({ onLogin }) {
  const [phone, setPhone] = useState("");
  const [email, setEmail] = useState("");
  const [name, setName] = useState("");
  const [status, setStatus] = useState(null);
  const [loading, setLoading] = useState(false);

  const handleAuth = async (mode) => {
    setLoading(true);
    setStatus(null);
    try {
      if (mode === "register") {
        const data = await apiRequest("/auth/register", {
          method: "POST",
          body: JSON.stringify({ phone, email: email || null, name: name || null })
        });
        onLogin({ userId: data.user_id, businessId: data.business_id });
      } else {
        const data = await apiRequest("/auth/login", {
          method: "POST",
          body: JSON.stringify({ identifier: phone || email })
        });
        onLogin({ userId: data.user_id, businessId: data.business_id });
      }
    } catch (error) {
      setStatus(error.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="min-h-screen flex items-center justify-center px-6 py-12">
      {/* Theme toggle in corner */}
      <div className="absolute top-4 right-4 z-20">
        <ThemeToggle />
      </div>

      <div className="w-full max-w-md animate-slide-up">
        {/* Header */}
        <div className="text-center mb-8">
          <h2 className="text-3xl font-bold mb-2">
            <span className="bg-gradient-to-r from-brand-500 to-brand-600 bg-clip-text text-transparent">
              Ingresar
            </span>
          </h2>
          <p className="text-sm opacity-60">
            Solo necesitamos tu teléfono para empezar
          </p>
        </div>

        {/* Form Card */}
        <div className="card p-6 shadow-soft-lg">
          <div className="space-y-5">
            {/* Phone Input */}
            <div>
              <label className="block text-sm font-medium mb-2 opacity-80">
                Teléfono
              </label>
              <input
                type="tel"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                placeholder="+54 11 5555 5555"
                className="chat-input"
              />
            </div>

            {/* Email Input */}
            <div>
              <label className="block text-sm font-medium mb-2 opacity-80">
                Email (opcional)
              </label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="tu@email.com"
                className="chat-input"
              />
            </div>

            {/* Name Input */}
            <div>
              <label className="block text-sm font-medium mb-2 opacity-80">
                Nombre (opcional)
              </label>
              <input
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Tu nombre"
                className="chat-input"
              />
            </div>

            {status && (
              <div className="p-3 rounded-xl bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800">
                <p className="text-sm text-red-600 dark:text-red-400">{status}</p>
              </div>
            )}

            <div className="flex flex-col gap-3 pt-2">
              <button
                onClick={() => handleAuth("login")}
                disabled={loading}
                className="btn-primary w-full py-3 disabled:opacity-50"
              >
                {loading ? (
                  <div className="w-4 h-4 spinner mx-auto" />
                ) : (
                  "Ingresar"
                )}
              </button>

              <button
                onClick={() => handleAuth("register")}
                disabled={loading}
                className="btn-ghost w-full py-3 border border-current opacity-70 hover:opacity-100"
              >
                Crear cuenta
              </button>
            </div>
          </div>
        </div>

        {/* Footer note */}
        <p className="text-center text-xs opacity-50 mt-6">
          Tus datos están seguros y solo se usan para personalizar tu experiencia
        </p>
      </div>
    </main>
  );
}