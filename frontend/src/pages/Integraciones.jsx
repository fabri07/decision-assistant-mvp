import { useState, useEffect } from "react";
import { apiRequest } from "../api/client.js";
import ServiceCard from "../components/ServiceCard.jsx";

export default function Integraciones({ businessId, userId, onBack }) {
  const [integrations, setIntegrations] = useState([]);
  const [webProfiles, setWebProfiles] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showAddProfile, setShowAddProfile] = useState(false);
  const [newProfile, setNewProfile] = useState({
    site_name: "", site_url: "", login_method: "form",
    username: "", password: "", api_key: "", notes: "",
  });

  useEffect(() => {
    fetchData();
  }, [businessId]);

  const fetchData = async () => {
    try {
      setLoading(true);
      const [intData, profileData] = await Promise.all([
        apiRequest(`/integrations/?business_id=${businessId}`),
        apiRequest(`/integrations/web-profiles/?business_id=${businessId}`),
      ]);
      setIntegrations(Array.isArray(intData) ? intData : []);
      setWebProfiles(Array.isArray(profileData) ? profileData : []);
    } catch (err) {
      console.error("Error fetching integrations:", err);
    } finally {
      setLoading(false);
    }
  };

  const handleConnect = async (provider) => {
    try {
      const result = await apiRequest(`/integrations/${provider}/connect?business_id=${businessId}&user_id=${userId}`, {
        method: "POST",
        body: JSON.stringify({ scopes: {} }),
      });
      if (result.action === "redirect" && result.url) {
        window.open(result.url, "_blank");
      } else {
        fetchData();
      }
    } catch (err) {
      console.error("Error connecting:", err);
    }
  };

  const handleDisconnect = async (provider) => {
    try {
      await apiRequest(`/integrations/${provider}/disconnect?business_id=${businessId}`, {
        method: "DELETE",
      });
      fetchData();
    } catch (err) {
      console.error("Error disconnecting:", err);
    }
  };

  const handleAddProfile = async (e) => {
    e.preventDefault();
    try {
      await apiRequest(`/integrations/web-profiles/?business_id=${businessId}&user_id=${userId}`, {
        method: "POST",
        body: JSON.stringify(newProfile),
      });
      setShowAddProfile(false);
      setNewProfile({ site_name: "", site_url: "", login_method: "form", username: "", password: "", api_key: "", notes: "" });
      fetchData();
    } catch (err) {
      console.error("Error adding profile:", err);
    }
  };

  const handleDeleteProfile = async (profileId) => {
    try {
      await apiRequest(`/integrations/web-profiles/${profileId}?business_id=${businessId}`, {
        method: "DELETE",
      });
      fetchData();
    } catch (err) {
      console.error("Error deleting profile:", err);
    }
  };

  return (
    <div className="min-h-screen bg-bg-primary">
      {/* Header */}
      <div className="border-b border-border-light dark:border-border-dark bg-bg-secondary">
        <div className="max-w-6xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <button onClick={onBack} className="text-sm text-brand-500 hover:text-brand-600">
              ← Volver al chat
            </button>
            <h1 className="text-lg font-semibold">Integraciones y Conexiones</h1>
          </div>
        </div>
      </div>

      <div className="max-w-6xl mx-auto px-6 py-6 space-y-8">
        {/* Servicios */}
        <section>
          <h2 className="text-base font-semibold mb-4 flex items-center gap-2">
            <span>🔗</span> Servicios conectados
          </h2>
          {loading ? (
            <div className="text-center py-8 text-text-muted">Cargando...</div>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
              {integrations.map((integration) => (
                <ServiceCard
                  key={integration.provider}
                  integration={integration}
                  onConnect={() => handleConnect(integration.provider)}
                  onDisconnect={() => handleDisconnect(integration.provider)}
                />
              ))}
            </div>
          )}
        </section>

        {/* Web Profiles */}
        <section>
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-semibold flex items-center gap-2">
              <span>🌐</span> Perfiles web (sitios externos)
            </h2>
            <button
              onClick={() => setShowAddProfile(!showAddProfile)}
              className="px-3 py-1.5 text-sm rounded-lg bg-brand-500 hover:bg-brand-600 text-white transition-colors"
            >
              + Agregar sitio
            </button>
          </div>

          {/* Add Profile Form */}
          {showAddProfile && (
            <form onSubmit={handleAddProfile} className="p-4 mb-4 rounded-xl border border-border-light dark:border-border-dark bg-bg-secondary">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 mb-3">
                <div>
                  <label className="block text-xs font-medium text-text-muted mb-1">Nombre del sitio</label>
                  <input
                    type="text"
                    required
                    value={newProfile.site_name}
                    onChange={(e) => setNewProfile({ ...newProfile, site_name: e.target.value })}
                    placeholder="MercadoLibre, Rappi, etc."
                    className="w-full px-3 py-2 rounded-lg bg-bg-tertiary border border-border-light dark:border-border-dark text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-text-muted mb-1">URL de login</label>
                  <input
                    type="url"
                    required
                    value={newProfile.site_url}
                    onChange={(e) => setNewProfile({ ...newProfile, site_url: e.target.value })}
                    placeholder="https://..."
                    className="w-full px-3 py-2 rounded-lg bg-bg-tertiary border border-border-light dark:border-border-dark text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-text-muted mb-1">Usuario / Email</label>
                  <input
                    type="text"
                    value={newProfile.username}
                    onChange={(e) => setNewProfile({ ...newProfile, username: e.target.value })}
                    placeholder="usuario@email.com"
                    className="w-full px-3 py-2 rounded-lg bg-bg-tertiary border border-border-light dark:border-border-dark text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-text-muted mb-1">Contraseña</label>
                  <input
                    type="password"
                    value={newProfile.password}
                    onChange={(e) => setNewProfile({ ...newProfile, password: e.target.value })}
                    placeholder="••••••••"
                    className="w-full px-3 py-2 rounded-lg bg-bg-tertiary border border-border-light dark:border-border-dark text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
                  />
                </div>
              </div>
              <div className="mb-3">
                <label className="block text-xs font-medium text-text-muted mb-1">Notas</label>
                <input
                  type="text"
                  value={newProfile.notes}
                  onChange={(e) => setNewProfile({ ...newProfile, notes: e.target.value })}
                  placeholder="Notas adicionales (opcional)"
                  className="w-full px-3 py-2 rounded-lg bg-bg-tertiary border border-border-light dark:border-border-dark text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
                />
              </div>
              <div className="flex items-center gap-2 justify-end">
                <button type="button" onClick={() => setShowAddProfile(false)} className="px-3 py-1.5 text-sm rounded-lg border border-border-light dark:border-border-dark hover:bg-bg-tertiary transition-colors">
                  Cancelar
                </button>
                <button type="submit" className="px-3 py-1.5 text-sm rounded-lg bg-brand-500 hover:bg-brand-600 text-white transition-colors flex items-center gap-1">
                  <span>🔒</span> Guardar credenciales
                </button>
              </div>
              <p className="mt-2 text-[10px] text-text-muted">Las credenciales se almacenan encriptadas con AES-256.</p>
            </form>
          )}

          {/* Profile List */}
          {webProfiles.length === 0 && !showAddProfile ? (
            <div className="text-center py-6 text-sm text-text-muted border border-dashed border-border-light dark:border-border-dark rounded-xl">
              No hay perfiles web configurados. Agrega sitios donde el agente pueda autenticarse.
            </div>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
              {webProfiles.map((profile) => (
                <div
                  key={profile.id}
                  className="p-3 rounded-xl border border-border-light dark:border-border-dark bg-bg-secondary hover:shadow-sm transition-shadow"
                >
                  <div className="flex items-center justify-between mb-1">
                    <div className="flex items-center gap-2">
                      <span>🌐</span>
                      <span className="text-sm font-medium">{profile.site_name}</span>
                    </div>
                    <div className="flex items-center gap-1">
                      {profile.has_credentials && (
                        <span className="text-[10px] px-1.5 py-0.5 rounded-full bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400">
                          🔒 Seguro
                        </span>
                      )}
                      <button
                        onClick={() => handleDeleteProfile(profile.id)}
                        className="text-xs text-red-500 hover:text-red-600 p-1"
                        title="Eliminar"
                      >
                        ✕
                      </button>
                    </div>
                  </div>
                  <p className="text-[11px] text-text-muted truncate">{profile.site_url}</p>
                  {profile.notes && <p className="text-[10px] text-text-muted mt-1">{profile.notes}</p>}
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
