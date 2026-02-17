/**
 * Página de Verificación de email y teléfono.
 */
import { useState, useEffect, useRef } from "react";
import { useLocation, useNavigate, Navigate } from "react-router-dom";
import { verificarCodigo, reenviarCodigo } from "../api/client";

export default function Verificacion() {
    const location = useLocation();
    const navigate = useNavigate();

    // Read state from route navigation (passed by Registro)
    const {
        userId,
        email,
        requiereEmail = true,
        requierePhone = true,
    } = location.state || {};

    // If no state (direct URL access), redirect to registro
    if (!userId) {
        return <Navigate to="/registro" replace />;
    }

    const [emailVerificado, setEmailVerificado] = useState(!requiereEmail);
    const [telefonoVerificado, setTelefonoVerificado] = useState(!requierePhone);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");
    const [successMessage, setSuccessMessage] = useState("");

    const [codigoEmail, setCodigoEmail] = useState(["", "", "", "", "", ""]);
    const [codigoTelefono, setCodigoTelefono] = useState(["", "", "", "", "", ""]);

    const [canResend, setCanResend] = useState(true);
    const [countdown, setCountdown] = useState(0);

    const emailInputsRef = useRef([]);
    const phoneInputsRef = useRef([]);

    // Countdown para reenvío
    useEffect(() => {
        if (countdown > 0) {
            const timer = setTimeout(() => setCountdown(countdown - 1), 1000);
            return () => clearTimeout(timer);
        } else {
            setCanResend(true);
        }
    }, [countdown]);

    const handleCodeChange = (index, value, type) => {
        if (!/^\d*$/.test(value)) return;

        const setter = type === "email" ? setCodigoEmail : setCodigoTelefono;
        const getter = type === "email" ? codigoEmail : codigoTelefono;
        const refs = type === "email" ? emailInputsRef : phoneInputsRef;

        const newCode = [...getter];
        newCode[index] = value.slice(-1);
        setter(newCode);

        // Auto-focus siguiente input
        if (value && index < 5) {
            refs.current[index + 1]?.focus();
        }
    };

    const handleKeyDown = (index, e, type) => {
        const refs = type === "email" ? emailInputsRef : phoneInputsRef;

        if (e.key === "Backspace" && !e.target.value && index > 0) {
            refs.current[index - 1]?.focus();
        }
    };

    const handlePaste = (e, type) => {
        e.preventDefault();
        const paste = e.clipboardData.getData("text").replace(/\D/g, "").slice(0, 6);
        const newCode = paste.split("");
        while (newCode.length < 6) newCode.push("");

        if (type === "email") {
            setCodigoEmail(newCode);
        } else {
            setCodigoTelefono(newCode);
        }
    };

    const handleVerificar = async (type) => {
        setLoading(true);
        setError("");
        setSuccessMessage("");

        const codigo = type === "email" ? codigoEmail.join("") : codigoTelefono.join("");

        try {
            const result = await verificarCodigo(userId, type, codigo);

            if (type === "email") {
                setEmailVerificado(true);
                setSuccessMessage("✓ Email verificado");
            } else {
                setTelefonoVerificado(true);
                setSuccessMessage("✓ Teléfono verificado");
            }

            // Si completó ambas verificaciones
            if (result.registro_completo) {
                setTimeout(() => {
                    navigate("/login");
                }, 1500);
            }
        } catch (err) {
            setError(err.message);
        } finally {
            setLoading(false);
        }
    };

    const handleReenviar = async (type) => {
        setCanResend(false);
        setCountdown(60);
        setError("");

        try {
            await reenviarCodigo(userId, type);
            setSuccessMessage(`Código reenviado a tu ${type === "email" ? "email" : "teléfono"}`);
        } catch (err) {
            setError(err.message);
            setCanResend(true);
            setCountdown(0);
        }
    };

    const CodeInput = ({ type, code, verified }) => (
        <div className={`p-6 rounded-2xl border ${verified ? "bg-green-500/10 border-green-500/50" : "bg-slate-800/50 border-slate-700/50"}`}>
            <div className="flex items-center justify-between mb-4">
                <div className="flex items-center gap-2">
                    <span className="text-2xl">{type === "email" ? "📧" : "📱"}</span>
                    <span className="font-medium text-white">
                        Código de {type === "email" ? "email" : "teléfono"}
                    </span>
                </div>
                {verified ? (
                    <span className="text-green-400 text-sm font-medium">✓ Verificado</span>
                ) : (
                    <button
                        onClick={() => handleReenviar(type)}
                        disabled={!canResend}
                        className="text-blue-400 hover:text-blue-300 text-sm disabled:text-slate-500"
                    >
                        {canResend ? "Reenviar" : `${countdown}s`}
                    </button>
                )}
            </div>

            {!verified && (
                <div className="space-y-4">
                    <div className="flex gap-2 justify-center">
                        {code.map((digit, index) => (
                            <input
                                key={index}
                                ref={(el) => {
                                    const refs = type === "email" ? emailInputsRef : phoneInputsRef;
                                    refs.current[index] = el;
                                }}
                                type="text"
                                inputMode="numeric"
                                maxLength={1}
                                value={digit}
                                onChange={(e) => handleCodeChange(index, e.target.value, type)}
                                onKeyDown={(e) => handleKeyDown(index, e, type)}
                                onPaste={(e) => handlePaste(e, type)}
                                className="w-12 h-14 text-center text-xl font-bold rounded-xl bg-slate-700/50 border border-slate-600 text-white focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all"
                            />
                        ))}
                    </div>

                    <button
                        onClick={() => handleVerificar(type)}
                        disabled={loading || code.join("").length !== 6}
                        className="w-full py-3 rounded-xl bg-gradient-to-r from-blue-500 to-purple-600 text-white font-semibold hover:from-blue-600 hover:to-purple-700 transition-all disabled:opacity-50 disabled:cursor-not-allowed"
                    >
                        {loading ? "Verificando..." : "Verificar"}
                    </button>
                </div>
            )}
        </div>
    );

    return (
        <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 p-4">
            <div className="w-full max-w-md">
                {/* Header */}
                <div className="text-center mb-8">
                    <div className="w-16 h-16 mx-auto rounded-2xl bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center mb-4">
                        <span className="text-3xl">{requiereEmail && requierePhone ? "✉️" : requiereEmail ? "📧" : "📱"}</span>
                    </div>
                    <h1 className="text-2xl font-bold text-white">Verificá tu cuenta</h1>
                    <p className="text-slate-400 mt-2">
                        {requiereEmail && requierePhone && (
                            <>Te enviamos códigos a tu email y teléfono</>
                        )}
                        {requiereEmail && !requierePhone && (
                            <>Te enviamos un código a <span className="text-blue-400">{email}</span></>
                        )}
                        {!requiereEmail && requierePhone && (
                            <>Te enviamos un código a tu teléfono</>
                        )}
                    </p>
                </div>

                {/* Messages */}
                {error && (
                    <div className="mb-4 p-3 rounded-xl bg-red-500/20 border border-red-500/50 text-red-300 text-sm text-center">
                        {error}
                    </div>
                )}

                {successMessage && (
                    <div className="mb-4 p-3 rounded-xl bg-green-500/20 border border-green-500/50 text-green-300 text-sm text-center">
                        {successMessage}
                    </div>
                )}

                {/* Verification forms */}
                <div className="space-y-4">
                    {requiereEmail && <CodeInput type="email" code={codigoEmail} verified={emailVerificado} />}
                    {requierePhone && <CodeInput type="phone" code={codigoTelefono} verified={telefonoVerificado} />}
                </div>

                {/* Back button */}
                <div className="text-center mt-6">
                    <button
                        onClick={() => navigate("/registro")}
                        className="text-slate-400 hover:text-white text-sm"
                    >
                        ← Volver al registro
                    </button>
                </div>

                {/* Progress indicator */}
                {(emailVerificado || telefonoVerificado) && (requiereEmail || requierePhone) && (
                    <div className="mt-6 text-center">
                        {requiereEmail && requierePhone && (
                            <>
                                <div className="flex justify-center gap-2 mb-2">
                                    <div className={`w-3 h-3 rounded-full ${emailVerificado ? "bg-green-500" : "bg-slate-600"}`} />
                                    <div className={`w-3 h-3 rounded-full ${telefonoVerificado ? "bg-green-500" : "bg-slate-600"}`} />
                                </div>
                                <p className="text-slate-400 text-sm">
                                    {emailVerificado && telefonoVerificado
                                        ? "¡Todo listo! Redirigiendo..."
                                        : `${(emailVerificado ? 1 : 0) + (telefonoVerificado ? 1 : 0)}/2 verificaciones completadas`}
                                </p>
                            </>
                        )}
                        {(requiereEmail && !requierePhone) || (!requiereEmail && requierePhone) && (
                            <p className="text-green-400 text-sm">
                                ¡Verificación completa! Redirigiendo...
                            </p>
                        )}
                    </div>
                )}
            </div>
        </div>
    );
}
