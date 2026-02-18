import { useEffect, useRef, useState } from "react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";
import { logUxEvent, reenviarCodigo, verificarCodigo } from "../api/client";
import { Alert } from "../components/ui/alert";
import { Button } from "../components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "../components/ui/card";
import { Input } from "../components/ui/input";

function OTPRow({ code, refs, onChange, onKeyDown, onPaste, disabled }) {
  return (
    <div className="flex gap-2 justify-center">
      {code.map((digit, index) => (
        <Input
          key={index}
          ref={(el) => {
            refs.current[index] = el;
          }}
          type="text"
          inputMode="numeric"
          maxLength={1}
          value={digit}
          disabled={disabled}
          onChange={(e) => onChange(index, e.target.value)}
          onKeyDown={(e) => onKeyDown(index, e)}
          onPaste={onPaste}
          className="w-12 h-14 text-center text-xl font-bold bg-slate-700/60 border-slate-600 text-white"
        />
      ))}
    </div>
  );
}

export default function Verificacion() {
  const location = useLocation();
  const navigate = useNavigate();
  const { userId, email, requiereEmail = true, requierePhone = true } = location.state || {};

  if (!userId) return <Navigate to="/registro" replace />;

  const [emailVerificado, setEmailVerificado] = useState(!requiereEmail);
  const [telefonoVerificado, setTelefonoVerificado] = useState(!requierePhone);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [successMessage, setSuccessMessage] = useState("");
  const [codigoEmail, setCodigoEmail] = useState(["", "", "", "", "", ""]);
  const [codigoTelefono, setCodigoTelefono] = useState(["", "", "", "", "", ""]);
  const [canResend, setCanResend] = useState(true);
  const [countdown, setCountdown] = useState(0);

  const emailRefs = useRef([]);
  const phoneRefs = useRef([]);

  useEffect(() => {
    logUxEvent("otp_verification_view", {
      user_id: userId,
      screen: "verificacion",
      step: "view",
      metadata: { requiere_email: requiereEmail, requiere_phone: requierePhone },
    });
  }, [userId, requiereEmail, requierePhone]);

  useEffect(() => {
    if (countdown <= 0) {
      setCanResend(true);
      return;
    }
    const timer = setTimeout(() => setCountdown((v) => v - 1), 1000);
    return () => clearTimeout(timer);
  }, [countdown]);

  const updateCode = (type, next) => {
    if (type === "email") setCodigoEmail(next);
    else setCodigoTelefono(next);
  };

  const handleCodeChange = (type, index, value) => {
    if (!/^\d*$/.test(value)) return;
    const current = type === "email" ? codigoEmail : codigoTelefono;
    const refs = type === "email" ? emailRefs : phoneRefs;
    const next = [...current];
    next[index] = value.slice(-1);
    updateCode(type, next);
    if (value && index < 5) refs.current[index + 1]?.focus();
  };

  const handleKeyDown = (type, index, e) => {
    const refs = type === "email" ? emailRefs : phoneRefs;
    if (e.key === "Backspace" && !e.currentTarget.value && index > 0) {
      refs.current[index - 1]?.focus();
    }
  };

  const handlePaste = (type, e) => {
    e.preventDefault();
    const clean = e.clipboardData.getData("text").replace(/\D/g, "").slice(0, 6);
    const next = clean.split("");
    while (next.length < 6) next.push("");
    updateCode(type, next);
  };

  const handleVerificar = async (type) => {
    const codigo = (type === "email" ? codigoEmail : codigoTelefono).join("");
    if (codigo.length !== 6) return;

    setLoading(true);
    setError("");
    setSuccessMessage("");
    logUxEvent("otp_verify_submit", { user_id: userId, screen: "verificacion", step: type });

    try {
      const result = await verificarCodigo(userId, type, codigo);
      if (type === "email") setEmailVerificado(true);
      else setTelefonoVerificado(true);

      setSuccessMessage(type === "email" ? "Email verificado" : "Telefono verificado");
      logUxEvent("otp_verify_success", { user_id: userId, screen: "verificacion", step: type });

      if (result.registro_completo) {
        logUxEvent("otp_registration_complete", { user_id: userId, screen: "verificacion", step: "done" });
        setTimeout(() => navigate("/login"), 900);
      }
    } catch (err) {
      const message = err.message || "No se pudo verificar el codigo";
      setError(message);
      logUxEvent("otp_verify_error", {
        user_id: userId,
        screen: "verificacion",
        step: type,
        metadata: { error: message },
      });
    } finally {
      setLoading(false);
    }
  };

  const handleReenviar = async (type) => {
    if (!canResend) return;
    setCanResend(false);
    setCountdown(60);
    setError("");
    logUxEvent("otp_resend_submit", { user_id: userId, screen: "verificacion", step: type });

    try {
      await reenviarCodigo(userId, type);
      setSuccessMessage(`Codigo reenviado (${type})`);
      logUxEvent("otp_resend_success", { user_id: userId, screen: "verificacion", step: type });
    } catch (err) {
      const message = err.message || "No se pudo reenviar";
      setError(message);
      setCanResend(true);
      setCountdown(0);
      logUxEvent("otp_resend_error", {
        user_id: userId,
        screen: "verificacion",
        step: type,
        metadata: { error: message },
      });
    }
  };

  const progress = (emailVerificado ? 1 : 0) + (telefonoVerificado ? 1 : 0);
  const total = (requiereEmail ? 1 : 0) + (requierePhone ? 1 : 0);
  const isComplete = (!requiereEmail || emailVerificado) && (!requierePhone || telefonoVerificado);

  const renderBox = (type) => {
    const verified = type === "email" ? emailVerificado : telefonoVerificado;
    const code = type === "email" ? codigoEmail : codigoTelefono;
    const refs = type === "email" ? emailRefs : phoneRefs;

    return (
      <Card className={`border ${verified ? "border-green-500/50 bg-green-500/10" : "border-slate-700/60 bg-slate-800/60"}`}>
        <CardHeader>
          <CardTitle className="text-base">{type === "email" ? "Codigo de email" : "Codigo de telefono"}</CardTitle>
          <CardDescription>
            {verified ? "Verificado" : canResend ? "Ingresa el OTP de 6 digitos" : `Reenvio en ${countdown}s`}
          </CardDescription>
        </CardHeader>
        {!verified && (
          <CardContent className="space-y-4">
            <OTPRow
              code={code}
              refs={refs}
              disabled={loading}
              onChange={(index, value) => handleCodeChange(type, index, value)}
              onKeyDown={(index, e) => handleKeyDown(type, index, e)}
              onPaste={(e) => handlePaste(type, e)}
            />
            <div className="flex gap-2">
              <Button className="flex-1" disabled={loading || code.join("").length !== 6} onClick={() => handleVerificar(type)}>
                {loading ? "Verificando..." : "Verificar"}
              </Button>
              <Button variant="outline" disabled={!canResend || loading} onClick={() => handleReenviar(type)}>
                Reenviar
              </Button>
            </div>
          </CardContent>
        )}
      </Card>
    );
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 p-4">
      <div className="w-full max-w-md space-y-4">
        <Card className="bg-slate-800/60 border-slate-700/60">
          <CardHeader>
            <CardTitle>Verificacion OTP</CardTitle>
            <CardDescription>
              {requiereEmail && requierePhone
                ? "Confirma email y telefono"
                : requiereEmail
                  ? `Confirma el codigo enviado a ${email}`
                  : "Confirma el codigo enviado a tu telefono"}
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {error && <Alert variant="destructive">{error}</Alert>}
            {successMessage && <Alert variant="success">{successMessage}</Alert>}
            {!isComplete && total > 0 && (
              <p className="text-sm text-slate-300">
                Progreso: {progress}/{total}
              </p>
            )}
            {isComplete && <Alert variant="success">Verificacion completa. Redirigiendo...</Alert>}
          </CardContent>
        </Card>

        {requiereEmail && renderBox("email")}
        {requierePhone && renderBox("phone")}

        <div className="text-center">
          <Button variant="ghost" onClick={() => navigate("/registro")}>
            Volver al registro
          </Button>
        </div>
      </div>
    </div>
  );
}

