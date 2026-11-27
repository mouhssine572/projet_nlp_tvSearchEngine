import { useEffect, useState } from "react";
import RatingPage from "./pages/RatingPage.jsx";
import RecommendationsPage from "./pages/RecommendationsPage.jsx";
import SearchPage from "./pages/SearchPage.jsx";

const PAGES = {
  search: { label: "Search", component: SearchPage },
  rating: { label: "Ratings", component: RatingPage },
  recommendations: { label: "Recommendations", component: RecommendationsPage },
};

const USER_ID_PATTERN = /^[A-Za-z0-9._-]{1,50}$/;

// Page affichée, gardée dans l'URL (#search, #rating, #recommendations)
const pageFromHash = () => (window.location.hash.slice(1) in PAGES ? window.location.hash.slice(1) : "search");

export default function App() {
  const [page, setPage] = useState(pageFromHash);
  const [userInput, setUserInput] = useState(localStorage.getItem("userId") || "default");
  const userValid = USER_ID_PATTERN.test(userInput);
  const [userId, setUserId] = useState(userValid ? userInput : "default");

  useEffect(() => {
    const onHashChange = () => setPage(pageFromHash());
    window.addEventListener("hashchange", onHashChange);
    return () => window.removeEventListener("hashchange", onHashChange);
  }, []);

  useEffect(() => {
    if (userValid) {
      setUserId(userInput);
      localStorage.setItem("userId", userInput);
    }
  }, [userInput, userValid]);

  const Page = PAGES[page].component;

  return (
    <div className="app-container">
      <header>
        <h1>Series Search and Recommendations</h1>
        <nav className="tabs">
          {Object.entries(PAGES).map(([key, { label }]) => (
            <a key={key} href={`#${key}`} className={key === page ? "tab active" : "tab"}>
              {label}
            </a>
          ))}
        </nav>
        <div className="user-field">
          <label htmlFor="user">User</label>
          <input id="user" type="text" value={userInput} onChange={(e) => setUserInput(e.target.value)} />
          {!userValid && <div className="error">Letters, digits, ".", "_" or "-" only (50 max).</div>}
        </div>
      </header>
      <main>
        <Page userId={userId} />
      </main>
    </div>
  );
}
