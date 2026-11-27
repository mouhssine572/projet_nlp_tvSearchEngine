import { useEffect, useState } from "react";
import { api } from "../api.js";
import SeriesCard from "../components/SeriesCard.jsx";
import Status from "../components/Status.jsx";
import { useRequest } from "../useRequest.js";

export default function RecommendationsPage({ userId }) {
  const [recommendations, setRecommendations] = useState(null);
  const recommend = useRequest();

  const load = () => recommend.run(async () => setRecommendations((await api.recommend(userId)).recommendations));

  useEffect(() => {
    setRecommendations(null);
  }, [userId]);

  return (
    <section>
      <h2>Recommendations for {userId}</h2>
      <p className="muted">Based on the series you rated 7/10 or more. Series you already rated are left out.</p>
      <button onClick={load} disabled={recommend.loading}>
        Get recommendations
      </button>
      <Status loading={recommend.loading} error={recommend.error} />
      {recommendations && recommendations.length === 0 && <p className="muted">No recommendation available.</p>}
      <ul className="series-grid">
        {(recommendations || []).map((serie) => (
          <SeriesCard key={serie} serie={serie} />
        ))}
      </ul>
    </section>
  );
}
