import { useCallback, useEffect, useState } from "react";
import { api } from "../api.js";
import SeriesCard from "../components/SeriesCard.jsx";
import Status from "../components/Status.jsx";
import { useRequest } from "../useRequest.js";

const PAGE_SIZE = 12;

export default function RatingPage({ userId }) {
  const [seriesList, setSeriesList] = useState([]);
  const [selected, setSelected] = useState("");
  const [rating, setRating] = useState("");
  const [message, setMessage] = useState("");
  const [rated, setRated] = useState(null);
  const [page, setPage] = useState(1);
  const seriesRequest = useRequest();
  const rateRequest = useRequest();
  const ratedRequest = useRequest();

  useEffect(() => {
    seriesRequest.run(async () => setSeriesList((await api.seriesNames()).series));
  }, [seriesRequest.run]);

  const loadRated = useCallback(
    (pageNumber) =>
      ratedRequest.run(async () => {
        const data = await api.ratedSeries(userId, pageNumber, PAGE_SIZE);
        // Après une suppression, la page courante peut être vide : on revient à la précédente
        if (data.rated_series.length === 0 && pageNumber > 1) {
          setPage(pageNumber - 1);
          return;
        }
        setRated(data);
      }),
    [userId, ratedRequest.run],
  );

  useEffect(() => {
    loadRated(page);
  }, [loadRated, page]);

  const handleRate = (event) => {
    event.preventDefault();
    setMessage("");
    rateRequest.run(async () => {
      const data = await api.rate(userId, selected, Number(rating));
      setMessage(data.message);
      loadRated(page);
    });
  };

  const handleDelete = (serie) =>
    ratedRequest.run(async () => {
      await api.deleteRating(userId, serie);
      await loadRated(page);
    });

  return (
    <section>
      <h2>Rate a series</h2>
      <form className="rating-form" onSubmit={handleRate}>
        <select value={selected} onChange={(e) => setSelected(e.target.value)}>
          <option value="">{seriesRequest.loading ? "Loading series…" : "Select a series"}</option>
          {seriesList.map((serie) => (
            <option key={serie} value={serie}>
              {serie}
            </option>
          ))}
        </select>
        <input
          type="number"
          min="1"
          max="10"
          placeholder="Note (1-10)"
          className="small-input"
          value={rating}
          onChange={(e) => setRating(e.target.value)}
        />
        <button type="submit" disabled={rateRequest.loading || !selected || !rating}>
          Rate
        </button>
      </form>
      <Status
        loading={rateRequest.loading}
        error={rateRequest.error || seriesRequest.error}
        message={message}
      />

      <h2>Rated series</h2>
      <Status loading={ratedRequest.loading} error={ratedRequest.error} />
      {rated && rated.total === 0 && <p className="muted">There are no rated series.</p>}
      <ul className="series-grid">
        {(rated?.rated_series || []).map((item) => (
          <SeriesCard key={item.serie} serie={item.serie}>
            <div>Note: {item.rating}</div>
            <button className="secondary" onClick={() => handleDelete(item.serie)} disabled={ratedRequest.loading}>
              Delete
            </button>
          </SeriesCard>
        ))}
      </ul>
      {rated && rated.pages > 1 && (
        <div className="pagination">
          <button className="secondary" onClick={() => setPage(page - 1)} disabled={page <= 1}>
            Previous
          </button>
          <span>
            Page {rated.page} / {rated.pages}
          </span>
          <button className="secondary" onClick={() => setPage(page + 1)} disabled={page >= rated.pages}>
            Next
          </button>
        </div>
      )}
    </section>
  );
}
