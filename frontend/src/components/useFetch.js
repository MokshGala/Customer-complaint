import { useCallback, useEffect, useState } from "react";
import { api } from "../api";

// Load JSON from the API; `reload()` refetches without a page reload.
export default function useFetch(path) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const reload = useCallback(() => {
    if (!path) return Promise.resolve();
    setLoading(true);
    return api(path)
      .then((d) => { setData(d); setError(""); })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [path]);

  useEffect(() => { reload(); }, [reload]);
  return { data, setData, error, loading, reload };
}
