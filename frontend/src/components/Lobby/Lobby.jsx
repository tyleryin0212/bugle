import { useState, useEffect } from "react";
import { useGame } from "../../context/GameContext";
import { fetchDaily, createSession } from "../../api/client";
import { getNickname, setNickname, getEarnedMedals } from "../../utils/medalStore";
import "./Lobby.css";

export default function Lobby() {
  const { state, dispatch } = useGame();
  const [difficulty, setDifficulty] = useState("easy");
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState(null);
  const [nick, setNick] = useState(getNickname);
  const [nickInput, setNickInput] = useState("");
  const earnedMedals = Object.values(getEarnedMedals());

  useEffect(() => {
    if (!state.dailyPair) {
      fetchDaily()
        .then((data) => dispatch({ type: "SET_DAILY", payload: data }))
        .catch(() => setError("Could not load puzzles. Is the server running?"));
    }
  }, [state.dailyPair, dispatch]);

  const selected = state.dailyPair?.[difficulty];

  const handleStart = async () => {
    if (!selected || starting) return;
    setStarting(true);
    try {
      const session = await createSession(selected.id);
      dispatch({ type: "START_SESSION", payload: session });
    } catch {
      setError("Failed to start session.");
      setStarting(false);
    }
  };

  const handleNickSubmit = (e) => {
    e.preventDefault();
    const trimmed = nickInput.trim();
    if (trimmed) {
      setNickname(trimmed);
      setNick(trimmed);
    }
  };

  // Nickname prompt (first visit)
  if (!nick) {
    return (
      <div className="lobby">
        <div className="lobby-header">
          <h1 className="lobby-title">BUGLE</h1>
          <p className="lobby-subtitle">Daily Debugging Puzzles</p>
        </div>
        <form className="nick-form" onSubmit={handleNickSubmit}>
          <label className="nick-label">Choose a nickname</label>
          <input
            className="nick-input"
            type="text"
            value={nickInput}
            onChange={(e) => setNickInput(e.target.value)}
            placeholder="e.g. debugKing42"
            maxLength={20}
            autoFocus
          />
          <button className="lobby-play-btn" type="submit" disabled={!nickInput.trim()}>
            Let's Go
          </button>
        </form>
      </div>
    );
  }

  return (
    <div className="lobby">
      <div className="lobby-header">
        <h1 className="lobby-title">BUGLE</h1>
        <p className="lobby-subtitle">Welcome back, {nick}</p>
      </div>

      {error && <p className="lobby-error">{error}</p>}

      {/* ── Medal collection ──────────────────────────────── */}
      {earnedMedals.length > 0 && (
        <div className="lobby-medals">
          <p className="lobby-medals-label">Your Medals</p>
          <div className="lobby-medals-row">
            {earnedMedals.map((m) => (
              <span key={m.id} className="lobby-medal" title={`${m.name}: ${m.description}`}>
                {m.icon}
              </span>
            ))}
          </div>
        </div>
      )}

      {!state.dailyPair ? (
        <p className="lobby-loading">Loading today's puzzles...</p>
      ) : (
        <>
          <div className="lobby-toggle">
            <button
              className={`toggle-btn ${difficulty === "easy" ? "toggle-btn--active" : ""}`}
              onClick={() => setDifficulty("easy")}
            >
              Easy
              <span className="toggle-detail">5 min &middot; 5 attempts</span>
            </button>
            <button
              className={`toggle-btn ${difficulty === "hard" ? "toggle-btn--active" : ""}`}
              onClick={() => setDifficulty("hard")}
            >
              Hard
              <span className="toggle-detail">20 min &middot; 10 attempts</span>
            </button>
          </div>

          {selected && (
            <div className="lobby-preview">
              <h2 className="preview-title">{selected.title}</h2>
              <div className="preview-meta">
                <span>{selected.language}</span>
                {selected.tags?.map((t) => (
                  <span key={t} className="preview-tag">{t}</span>
                ))}
              </div>
              <p className="preview-body">{selected.body}</p>
            </div>
          )}

          <button
            className="lobby-play-btn"
            onClick={handleStart}
            disabled={starting}
          >
            {starting ? "Starting..." : "Play"}
          </button>
        </>
      )}
    </div>
  );
}
