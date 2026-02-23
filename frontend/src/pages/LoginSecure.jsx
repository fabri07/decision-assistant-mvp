import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { logUxEvent, loginReenviarCodigo, loginStep1, loginVerify } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { Alert } from "../components/ui/alert";
import { Button } from "../components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "../components/ui/card";
import { Input } from "../components/ui/input";
import { Label } from "../components/ui/label";
import VektorLogo from "../components/VektorLogo";

export default function LoginSecure() {
  const navigate = useNavigate();
  const { login } = useAuth();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [successMessage, setSuccessMessage] = useState("");
  const [step, setStep] = useState(1);
  const [userId, setUserId] = useState(null);
  const [userEmail, setUserEmail] = useState("");
  const [formData, setFormData] = useState({ email: "", password: "" });
  const [codigo, setCodigo] = useState(["", "", "", "", "", ""]);
  const [canResend, setCanResend] = useState(true);
  const [countdown, setCountdown] = useState(0);
  const codeRefs = useRef([]);
  const verifyingRef = useRef(false);

  useEffect(() => {
    logUxEvent("login_view", { screen: "login", step: "credentials" });
  }, []);

  useEffect(() => {
    if (countdown <= 0) {
      setCanResend(true);
      return;
    }
    const timer = setTimeout(() => setCountdown((v) => v - 1), 1000);
    return () => clearTimeout(timer);
  }, [countdown]);

  const handleSubmitCredentials = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    setSuccessMessage("");
    logUxEvent("login_submit", { screen: "login", step: "credentials", metadata: { email: formData.email } });

    try {
      const result = await loginStep1(formData.email, formData.password);
      setUserId(result.user_id);
      setUserEmail(result.email);
      setStep(2);
      setSuccessMessage(result.mensaje || "Codigo enviado");
      logUxEvent("login_code_sent", { user_id: result.user_id, screen: "login", step: "otp" });
      setTimeout(() => codeRefs.current[0]?.focus(), 50);
    } catch (err) {
      const message = err.message || "No se pudo iniciar sesion";
      setError(message);
      logUxEvent("login_error", { screen: "login", step: "credentials", metadata: { error: message } });
    } finally {
      setLoading(false);
    }
  };

  const handleVerifyCode = async () => {
    const otp = codigo.join("");
    if (otp.length !== 6) return;
    if (!userId) {
      setError("Sesión expirada. Volvé a ingresar tus credenciales.");
      setStep(1);
      setCodigo(["", "", "", "", "", ""]);
      return;
    }
    if (verifyingRef.current) return;

    verifyingRef.current = true;
    setLoading(true);
    setError("");
    setSuccessMessage("");
    logUxEvent("login_otp_submit", { user_id: userId, screen: "login", step: "otp" });

    try {
      const result = await loginVerify(userId, otp);
      login(result.user);
      logUxEvent("login_success", { user_id: userId, screen: "login", step: "done" });
      navigate("/chat");
    } catch (err) {
      const message = err.message || "Codigo OTP invalido";
      setError(message);
      setCodigo(["", "", "", "", "", ""]);
      codeRefs.current[0]?.focus();
      logUxEvent("login_otp_error", { user_id: userId, screen: "login", step: "otp", metadata: { error: message } });
    } finally {
      setLoading(false);
      verifyingRef.current = false;
    }
  };

  const handleResend = async () => {
    if (!userId || !canResend) return;
    setCanResend(false);
    setCountdown(60);
    setError("");
    logUxEvent("login_otp_resend_submit", { user_id: userId, screen: "login", step: "otp" });

    try {
      await loginReenviarCodigo(userId);
      setSuccessMessage("Codigo reenviado");
      logUxEvent("login_otp_resend_success", { user_id: userId, screen: "login", step: "otp" });
    } catch (err) {
      const message = err.message || "No se pudo reenviar el codigo";
      setError(message);
      setCanResend(true);
      setCountdown(0);
      logUxEvent("login_otp_resend_error", { user_id: userId, screen: "login", step: "otp", metadata: { error: message } });
    }
  };

  const handleCodeChange = (index, value) => {
    if (!/^\d*$/.test(value)) return;
    const next = [...codigo];
    next[index] = value.slice(-1);
    setCodigo(next);
    if (value && index < 5) codeRefs.current[index + 1]?.focus();
  };

  const handleCodeKeyDown = (index, e) => {
    if (e.key === "Backspace" && !e.currentTarget.value && index > 0) {
      codeRefs.current[index - 1]?.focus();
    }
  };

  const handleCodePaste = (e) => {
    e.preventDefault();
    const clean = e.clipboardData.getData("text").replace(/\D/g, "").slice(0, 6);
    const next = clean.split("");
    while (next.length < 6) next.push("");
    setCodigo(next);
  };

  useEffect(() => {
    if (step === 2 && codigo.join("").length === 6 && !loading) {
      handleVerifyCode();
    }
  }, [codigo, step]);

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 p-4 relative overflow-hidden">
      {/* Background decorative blurs */}
      <div className="absolute top-1/4 -left-20 w-72 h-72 bg-brand-500/20 rounded-full blur-3xl" />
      <div className="absolute bottom-1/4 -right-20 w-72 h-72 bg-sky-500/15 rounded-full blur-3xl" />
      <div className="w-full max-w-md relative z-10">
        <div className="flex justify-center mb-6">
          <VektorLogo className="w-[180px] h-auto opacity-95" showText={false} />
        </div>
        <Card className="bg-slate-800/40 backdrop-blur-xl border-slate-700/40 shadow-2xl shadow-black/20">
          <CardHeader>
            <CardTitle>{step === 1 ? "Iniciar sesion" : "Verificacion OTP"}</CardTitle>
            <CardDescription>
              {step === 1 ? "Ingresa tus credenciales" : `Enviamos un codigo a ${userEmail || formData.email}`}
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {error && <Alert variant="destructive">{error}</Alert>}
            {successMessage && !error && <Alert variant="success">{successMessage}</Alert>}

            {step === 1 ? (
              <form className="space-y-4" onSubmit={handleSubmitCredentials}>
                <div>
                  <Label htmlFor="email">Email</Label>
                  <Input
                    id="email"
                    type="email"
                    value={formData.email}
                    onChange={(e) => setFormData((prev) => ({ ...prev, email: e.target.value }))}
                    required
                    placeholder="juan@ejemplo.com"
                    className="mt-1 bg-slate-700/40 backdrop-blur-sm border-slate-600/50 text-white placeholder:text-slate-400 focus:border-brand-400/60 focus:ring-brand-400/20"
                  />
                </div>
                <div>
                  <Label htmlFor="password">Contrasena</Label>
                  <Input
                    id="password"
                    type="password"
                    value={formData.password}
                    onChange={(e) => setFormData((prev) => ({ ...prev, password: e.target.value }))}
                    required
                    placeholder="Tu contrasena"
                    className="mt-1 bg-slate-700/40 backdrop-blur-sm border-slate-600/50 text-white placeholder:text-slate-400 focus:border-brand-400/60 focus:ring-brand-400/20"
                  />
                </div>
                <Button type="submit" className="w-full" disabled={loading}>
                  {loading ? "Verificando..." : "Continuar"}
                </Button>
                <div className="text-center text-sm text-slate-400">
                  No tenes cuenta?{" "}
                  <button type="button" className="text-brand-400 hover:text-brand-300" onClick={() => navigate("/registro")}>
                    Registrate
                  </button>
                </div>
              </form>
            ) : (
              <div className="space-y-4">
                <div className="flex gap-2 justify-center">
                  {codigo.map((digit, index) => (
                    <Input
                      key={index}
                      ref={(el) => {
                        codeRefs.current[index] = el;
                      }}
                      type="text"
                      inputMode="numeric"
                      maxLength={1}
                      autoFocus={index === 0}
                      value={digit}
                      onChange={(e) => handleCodeChange(index, e.target.value)}
                      onKeyDown={(e) => handleCodeKeyDown(index, e)}
                      onPaste={handleCodePaste}
                      className="w-12 h-14 text-center text-xl font-bold bg-slate-700/40 backdrop-blur-sm border-slate-600/50 text-white focus:border-brand-400/60 focus:ring-brand-400/20"
                    />
                  ))}
                </div>

                <Button className="w-full" disabled={loading || codigo.join("").length !== 6} onClick={handleVerifyCode}>
                  {loading ? "Verificando..." : "Verificar codigo"}
                </Button>

                <div className="flex items-center justify-between text-sm">
                  <Button
                    variant="ghost"
                    onClick={() => {
                      setStep(1);
                      setError("");
                      setSuccessMessage("");
                      setCodigo(["", "", "", "", "", ""]);
                      logUxEvent("login_otp_back", { user_id: userId, screen: "login", step: "otp" });
                    }}
                  >
                    Volver
                  </Button>
                  <Button variant="outline" onClick={handleResend} disabled={!canResend}>
                    {canResend ? "Reenviar codigo" : `Reenviar en ${countdown}s`}
                  </Button>
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
