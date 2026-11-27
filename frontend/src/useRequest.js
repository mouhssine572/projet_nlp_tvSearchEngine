import { useCallback, useState } from "react";

// Lance un appel à l'API en gérant l'indicateur de chargement et le message d'erreur
export function useRequest() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const run = useCallback(async (call) => {
    setLoading(true);
    setError("");
    try {
      return await call();
    } catch (err) {
      setError(err.message);
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  return { loading, error, run };
}
