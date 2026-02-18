import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { logUxEvent, registro } from "../api/client";
import { Alert } from "../components/ui/alert";
import { Button } from "../components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "../components/ui/card";
import { Input } from "../components/ui/input";
import { Label } from "../components/ui/label";

function StrengthMeter({ score }) {
  const colors = [
    "bg-slate-600",
    "bg-red-500",
    "bg-orange-500",
    "bg-yellow-500",
    "bg-green-500",
    "bg-emerald-500",
  ];
  const labels = ["", "Muy debil", "Debil", "Aceptable", "Fuerte", "Muy fuerte"];

  return (
    <div className="mt-2 space-y-1">
      <div className="flex h-1 gap-1">
        {[1, 2, 3, 4, 5].map((n) => (
          <div key={n} className={`flex-1 rounded ${n <= score ? colors[score] : "bg-slate-700"}`} />
        ))}
      </div>
      <p className="text-xs text-text-muted">{labels[score]}</p>
    </div>
  );
}

export default function Registro() {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [passwordStrength, setPasswordStrength] = useState(0);
  const [formData, setFormData] = useState({
    nombre: "",
    email: "",
    password: "",
    telefono: "",
    metodo_verificacion: "email",
  });

  useEffect(() => {
    logUxEvent("registro_view", { screen: "registro", step: "form" });
  }, []);

  const handlePasswordChange = (value) => {
    setFormData((prev) => ({ ...prev, password: value }));
    let strength = 0;
    if (value.length >= 8) strength++;
    if (/[A-Z]/.test(value)) strength++;
    if (/[a-z]/.test(value)) strength++;
    if (/[0-9]/.test(value)) strength++;
    if (/[^A-Za-z0-9]/.test(value)) strength++;
    setPasswordStrength(strength);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    logUxEvent("registro_submit", { screen: "registro", step: "submit", metadata: { metodo: formData.metodo_verificacion } });

    try {
      const result = await registro(formData);
      logUxEvent("registro_success", {
        user_id: result.user_id,
        screen: "registro",
        step: "success",
        metadata: {
          requiere_email: result.requiere_verificacion_email,
          requiere_phone: result.requiere_verificacion_telefono,
        },
      });
      navigate("/verificacion", {
        state: {
          userId: result.user_id,
          email: formData.email,
          requiereEmail: result.requiere_verificacion_email,
          requierePhone: result.requiere_verificacion_telefono,
        },
      });
    } catch (err) {
      const message = err.message || "No se pudo completar el registro";
      setError(message);
      logUxEvent("registro_error", { screen: "registro", step: "submit", metadata: { error: message } });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 p-4">
      <div className="w-full max-w-md">
        <div className="text-center mb-6">
          <div className="w-16 h-16 mx-auto rounded-2xl bg-gradient-to-br from-brand-500 to-brand-700 flex items-center justify-center mb-4">
            <span className="text-3xl">R</span>
          </div>
          <h1 className="text-2xl font-bold text-white">Crear cuenta</h1>
          <p className="text-slate-400 mt-1">Registrate para continuar</p>
        </div>

        <Card className="bg-slate-800/60 backdrop-blur-xl border-slate-700/60">
          <CardHeader>
            <CardTitle>Datos de acceso</CardTitle>
            <CardDescription>Completá el formulario y validá tu OTP</CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <Label htmlFor="nombre">Nombre completo</Label>
                <Input
                  id="nombre"
                  value={formData.nombre}
                  onChange={(e) => setFormData((prev) => ({ ...prev, nombre: e.target.value }))}
                  required
                  placeholder="Juan Perez"
                  className="mt-1 bg-slate-700/60 border-slate-600 text-white placeholder:text-slate-400"
                />
              </div>

              <div>
                <Label htmlFor="email">Email</Label>
                <Input
                  id="email"
                  type="email"
                  value={formData.email}
                  onChange={(e) => setFormData((prev) => ({ ...prev, email: e.target.value }))}
                  required
                  placeholder="juan@ejemplo.com"
                  className="mt-1 bg-slate-700/60 border-slate-600 text-white placeholder:text-slate-400"
                />
              </div>

              <div>
                <Label htmlFor="password">Contrasena</Label>
                <Input
                  id="password"
                  type="password"
                  value={formData.password}
                  onChange={(e) => handlePasswordChange(e.target.value)}
                  required
                  placeholder="Minimo 8 caracteres"
                  className="mt-1 bg-slate-700/60 border-slate-600 text-white placeholder:text-slate-400"
                />
                {formData.password && <StrengthMeter score={passwordStrength} />}
              </div>

              <div className="space-y-2">
                <Label>Metodo de verificacion</Label>
                {[
                  { value: "email", title: "Email", desc: "Codigo por email" },
                  { value: "phone", title: "SMS", desc: "Codigo por telefono" },
                  { value: "both", title: "Ambos", desc: "Email y telefono" },
                ].map((option) => (
                  <label
                    key={option.value}
                    className="flex items-center gap-3 p-3 rounded-xl border border-slate-600 bg-slate-700/40 cursor-pointer"
                  >
                    <input
                      type="radio"
                      name="metodo"
                      value={option.value}
                      checked={formData.metodo_verificacion === option.value}
                      onChange={(e) => setFormData((prev) => ({ ...prev, metodo_verificacion: e.target.value }))}
                    />
                    <div>
                      <div className="text-sm font-medium text-white">{option.title}</div>
                      <div className="text-xs text-slate-400">{option.desc}</div>
                    </div>
                  </label>
                ))}
              </div>

              {(formData.metodo_verificacion === "phone" || formData.metodo_verificacion === "both") && (
                <div>
                  <Label htmlFor="telefono">Telefono</Label>
                  <Input
                    id="telefono"
                    type="tel"
                    value={formData.telefono}
                    onChange={(e) => setFormData((prev) => ({ ...prev, telefono: e.target.value }))}
                    required
                    placeholder="1112345678"
                    className="mt-1 bg-slate-700/60 border-slate-600 text-white placeholder:text-slate-400"
                  />
                </div>
              )}

              {error && <Alert variant="destructive">{error}</Alert>}

              <Button type="submit" disabled={loading} className="w-full">
                {loading ? "Creando cuenta..." : "Crear cuenta"}
              </Button>

              <div className="text-center text-sm text-slate-400">
                Ya tenes cuenta?{" "}
                <button
                  type="button"
                  className="text-brand-400 hover:text-brand-300"
                  onClick={() => navigate("/login")}
                >
                  Inicia sesion
                </button>
              </div>
            </form>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

