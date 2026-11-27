// Appels à l'API FastAPI. Les URL sont relatives : l'interface est servie par l'API
// (ou par le serveur de développement de Vite, qui redirige ces routes vers l'API).

const formatDetail = (detail) => {
  if (Array.isArray(detail)) {
    // Erreurs de validation (422) : un message par champ invalide
    return detail.map((error) => `${error.loc[error.loc.length - 1]}: ${error.msg}`).join(" ; ");
  }
  return detail;
};

async function request(url, options) {
  let response;
  try {
    response = await fetch(url, options);
  } catch {
    throw new Error("Unable to reach the API. Is the server running?");
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(formatDetail(data.detail) || `Error ${response.status}`);
  }
  return data;
}

const json = (method, body) => ({
  method,
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

const query = (params) => new URLSearchParams(params).toString();

export const api = {
  seriesNames: (page = 1, pageSize = 200) => request(`/series-names?${query({ page, page_size: pageSize })}`),
  search: (body) => request("/search", json("POST", body)),
  recommend: (userId, topN = 8) => request(`/recommend?${query({ user_id: userId, top_n: topN })}`),
  rate: (userId, serieName, rating) =>
    request("/rate", json("POST", { user_id: userId, serie_name: serieName, rating })),
  ratedSeries: (userId, page = 1, pageSize = 20) =>
    request(`/rated-series?${query({ user_id: userId, page, page_size: pageSize })}`),
  deleteRating: (userId, serieName) =>
    request(`/rated-series/${encodeURIComponent(serieName)}?${query({ user_id: userId })}`, { method: "DELETE" }),
};
