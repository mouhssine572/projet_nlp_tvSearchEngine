export default function SeriesCard({ serie, children }) {
  return (
    <li className="series-card">
      <img src={`/images/${serie}.jpg`} alt={serie} className="series-image" loading="lazy" />
      <div className="series-name">{serie}</div>
      {children}
    </li>
  );
}
