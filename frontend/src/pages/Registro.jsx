/**
 * Página de Registro con validación de contraseña en tiempo real.
 */
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { registro } from "../api/client";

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
        metodo_verificacion: "email", // "email", "phone", o "both"
    });

    const handlePasswordChange = (e) => {
        const password = e.target.value;
        setFormData({ ...formData, password });

        // Calcular fortaleza simple
        let strength = 0;
        if (password.length >= 8) strength++;
        if (/[A-Z]/.test(password)) strength++;
        if (/[a-z]/.test(password)) strength++;
        if (/[0-9]/.test(password)) strength++;
        if (/[^A-Za-z0-9]/.test(password)) strength++;
        setPasswordStrength(strength);
    };

    const getStrengthColor = () => {
        const colors = ["#ef4444", "#f97316", "#eab308", "#22c55e", "#16a34a"];
        return colors[passwordStrength - 1] || "#e5e7eb";
    };

    const getStrengthText = () => {
        const texts = ["", "Muy débil", "Débil", "Aceptable", "Fuerte", "Muy fuerte"];
        return texts[passwordStrength] || "";
    };

    const handleSubmit = async (e) => {
        e.preventDefault();
        setLoading(true);
        setError("");

        try {
            const result = await registro(formData);
            navigate("/verificacion", {
                state: {
                    userId: result.user_id,
                    email: formData.email,
                    requiereEmail: result.requiere_verificacion_email,
                    requierePhone: result.requiere_verificacion_telefono,
                },
            });
        } catch (err) {
            setError(err.message);
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 p-4">
            <div className="w-full max-w-md">
                {/* Logo */}
                <div className="text-center mb-8">
                    <div className="w-16 h-16 mx-auto rounded-2xl bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center mb-4">
                        <span className="text-3xl">🚀</span>
                    </div>
                    <h1 className="text-2xl font-bold text-white">Crear cuenta</h1>
                    <p className="text-slate-400 mt-2">Registrate para comenzar</p>
                </div>

                {/* Form */}
                <form onSubmit={handleSubmit} className="bg-slate-800/50 backdrop-blur-xl rounded-2xl p-6 border border-slate-700/50 space-y-4">
                    <div>
                        <label className="block text-sm font-medium text-slate-300 mb-1">
                            Nombre completo
                        </label>
                        <input
                            type="text"
                            value={formData.nombre}
                            onChange={(e) => setFormData({ ...formData, nombre: e.target.value })}
                            required
                            placeholder="Juan Pérez"
                            className="w-full px-4 py-3 rounded-xl bg-slate-700/50 border border-slate-600 text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all"
                        />
                    </div>

                    <div>
                        <label className="block text-sm font-medium text-slate-300 mb-1">
                            Email
                        </label>
                        <input
                            type="email"
                            value={formData.email}
                            onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                            required
                            placeholder="juan@ejemplo.com"
                            className="w-full px-4 py-3 rounded-xl bg-slate-700/50 border border-slate-600 text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all"
                        />
                    </div>

                    <div>
                        <label className="block text-sm font-medium text-slate-300 mb-2">
                            Método de verificación
                        </label>
                        <div className="space-y-2">
                            <label className="flex items-center gap-3 p-3 rounded-xl bg-slate-700/30 border border-slate-600 cursor-pointer hover:border-blue-500 transition-all">
                                <input
                                    type="radio"
                                    name="metodo"
                                    value="email"
                                    checked={formData.metodo_verificacion === "email"}
                                    onChange={(e) => setFormData({ ...formData, metodo_verificacion: e.target.value })}
                                    className="w-4 h-4 text-blue-500"
                                />
                                <div>
                                    <div className="text-white font-medium">Email</div>
                                    <div className="text-xs text-slate-400">Recibir código por email</div>
                                </div>
                            </label>
                            <label className="flex items-center gap-3 p-3 rounded-xl bg-slate-700/30 border border-slate-600 cursor-pointer hover:border-blue-500 transition-all">
                                <input
                                    type="radio"
                                    name="metodo"
                                    value="phone"
                                    checked={formData.metodo_verificacion === "phone"}
                                    onChange={(e) => setFormData({ ...formData, metodo_verificacion: e.target.value })}
                                    className="w-4 h-4 text-blue-500"
                                />
                                <div>
                                    <div className="text-white font-medium">SMS</div>
                                    <div className="text-xs text-slate-400">Recibir código por teléfono</div>
                                </div>
                            </label>
                            <label className="flex items-center gap-3 p-3 rounded-xl bg-slate-700/30 border border-slate-600 cursor-pointer hover:border-blue-500 transition-all">
                                <input
                                    type="radio"
                                    name="metodo"
                                    value="both"
                                    checked={formData.metodo_verificacion === "both"}
                                    onChange={(e) => setFormData({ ...formData, metodo_verificacion: e.target.value })}
                                    className="w-4 h-4 text-blue-500"
                                />
                                <div>
                                    <div className="text-white font-medium">Ambos</div>
                                    <div className="text-xs text-slate-400">Recibir códigos por email y teléfono</div>
                                </div>
                            </label>
                        </div>
                    </div>

                    <div>
                        <label className="block text-sm font-medium text-slate-300 mb-1">
                            Contraseña
                        </label>
                        <input
                            type="password"
                            value={formData.password}
                            onChange={handlePasswordChange}
                            required
                            placeholder="Mínimo 8 caracteres"
                            className="w-full px-4 py-3 rounded-xl bg-slate-700/50 border border-slate-600 text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all"
                        />

                        {formData.password && (
                            <div className="mt-2">
                                <div className="flex gap-1 h-1">
                                    {[1, 2, 3, 4, 5].map((i) => (
                                        <div
                                            key={i}
                                            className="flex-1 rounded"
                                            style={{
                                                backgroundColor: i <= passwordStrength ? getStrengthColor() : "#374151",
                                            }}
                                        />
                                    ))}
                                </div>
                                <p className="text-sm text-slate-400 mt-1">{getStrengthText()}</p>
                            </div>
                        )}
                    </div>

                    {(formData.metodo_verificacion === "phone" || formData.metodo_verificacion === "both") && (
                        <div>
                            <label className="block text-sm font-medium text-slate-300 mb-1">
                                Teléfono (Argentina)
                            </label>
                            <input
                                type="tel"
                                value={formData.telefono}
                                onChange={(e) => setFormData({ ...formData, telefono: e.target.value })}
                                required
                                placeholder="1112345678"
                                className="w-full px-4 py-3 rounded-xl bg-slate-700/50 border border-slate-600 text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition-all"
                            />
                            <p className="text-xs text-slate-500 mt-1">
                                Ingresá el número completo (código de área + número) sin espacios
                            </p>
                        </div>
                    )}

                    {error && (
                        <div className="p-3 rounded-xl bg-red-500/20 border border-red-500/50 text-red-300 text-sm">
                            {error}
                        </div>
                    )}

                    <button
                        type="submit"
                        disabled={loading}
                        className="w-full py-3 rounded-xl bg-gradient-to-r from-blue-500 to-purple-600 text-white font-semibold hover:from-blue-600 hover:to-purple-700 transition-all disabled:opacity-50 disabled:cursor-not-allowed"
                    >
                        {loading ? (
                            <span className="flex items-center justify-center gap-2">
                                <span className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                                Creando cuenta...
                            </span>
                        ) : (
                            "Crear cuenta"
                        )}
                    </button>

                    <div className="text-center text-sm text-slate-400 pt-2">
                        ¿Ya tenés cuenta?{" "}
                        <button
                            type="button"
                            onClick={() => navigate("/login")}
                            className="text-blue-400 hover:text-blue-300 font-medium"
                        >
                            Iniciá sesión
                        </button>
                    </div>
                </form>
            </div>
        </div>
    );
}
