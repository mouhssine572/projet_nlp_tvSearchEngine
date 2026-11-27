import { useState } from "react";
import { api } from "../api.js";
import SeriesCard from "../components/SeriesCard.jsx";
import Status from "../components/Status.jsx";
import { useRequest } from "../useRequest.js";

export default function SearchPage() {
  const [query, setQuery] = useState("");
  const [lang, setLang] = useState("auto");
  const [topN, setTopN] = useState(3);
  const [results, setResults] = useState(null);
  const [detectedLang, setDetectedLang] = useState("");
  const search = useRequest();

  const handleSubmit = (event) => {
    event.preventDefault();
    search.run(async () => {
      const data = await api.search({ query, lang, top_n: Number(topN) });
      setResults(data.results);
      setDetectedLang(data.lang);
    });
  };

  return (
    <section>
      <form className="search-form" onSubmit={handleSubmit}>
        <div className="field">
          <label htmlFor="lang">Language</label>
          <select id="lang" value={lang} onChange={(e) => setLang(e.target.value)}>
            <option value="auto">Auto</option>
            <option value="en">English</option>
            <option value="fr">French</option>
          </select>
        </div>
        <div className="field grow">
          <label htmlFor="query">Keywords</label>
          <input
            id="query"
            type="text"
            placeholder="Entrez des mots-clés"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
        </div>
        <div className="field">
          <label htmlFor="top-n">Results</label>
          <input
            id="top-n"
            type="number"
            min="1"
            max="20"
            className="small-input"
            value={topN}
            onChange={(e) => setTopN(e.target.value)}
          />
        </div>
        <button type="submit" disabled={search.loading || !query.trim()}>
          Search
        </button>
      </form>

      <Status loading={search.loading} error={search.error} />
      {detectedLang && <p className="muted">Language: {detectedLang}</p>}
      {results && results.length === 0 && <p className="muted">No series found.</p>}
      <ul className="series-grid">
        {(results || []).map((result) => (
          <SeriesCard key={result.serie} serie={result.serie}>
            {(result.year || result.genre) && (
              <div className="muted">{[result.year, result.genre].filter(Boolean).join(" · ")}</div>
            )}
            <div>Score: {result.score.toFixed(2)}</div>
            {result.keywords.length > 0 && (
              <div className="keywords">
                {result.keywords.map((keyword) => (
                  <span key={keyword} className="keyword">
                    {keyword}
                  </span>
                ))}
              </div>
            )}
            {result.excerpt && <p className="excerpt">{result.excerpt}</p>}
          </SeriesCard>
        ))}
      </ul>
    </section>
  );
}
