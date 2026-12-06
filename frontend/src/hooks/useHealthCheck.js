import { useCallback, useEffect, useState } from "react";
import { fetchHealthStatus } from "../services/healthService";

export function useHealthCheck() {
  const [health, setHealth] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const checkHealth = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const payload = await fetchHealthStatus();
      setHealth(payload?.data || null);
    } catch (err) {
      setError(err?.message || "Unable to reach backend API");
      setHealth(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    checkHealth();
  }, [checkHealth]);

  return { health, loading, error, refresh: checkHealth };
}
