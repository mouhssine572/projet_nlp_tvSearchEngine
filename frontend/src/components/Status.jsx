export default function Status({ loading, error, message }) {
  return (
    <div className="status" aria-live="polite">
      {loading && (
        <div className="loader">
          <span className="spinner" /> Loading…
        </div>
      )}
      {!loading && error && <div className="error">{error}</div>}
      {!loading && !error && message && <div className="success">{message}</div>}
    </div>
  );
}
