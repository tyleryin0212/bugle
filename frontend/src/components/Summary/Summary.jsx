import { useState, useEffect } from "react";
import { useGame } from "../../context/GameContext";
import { saveMedals, markCompleted } from "../../utils/medalStore";
import TrailBar from "../Game/TrailBar";
import "./Summary.css";

export default function Summary() {
  const { state, dispatch } = useGame();
  const [copied, setCopied] = useState(false);

  // Persist medals + completed question on mount (runs once)
  useEffect(() => {
    if (state.medals.length > 0 && state.question?.id) {
      saveMedals(state.medals, state.question.id);
    }
    if (state.question?.id) {
      markCompleted(state.question.id);
    }
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const handleCopy = () => {
    if (state.trailString) {
      navigator.clipboard.writeText(state.trailString).then(() => {
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
      });
    }
  };

  return (
    <div className="summary">
      {/* ── Result Box ─────────────────────────────────────── */}
      <div className="summary-box result-box">
        <h1 className="result-heading">
          {state.solved ? "Solved!" : "Game Over"}
        </h1>
        <TrailBar trail={state.trail} maxAttempts={state.maxAttempts} />
        <div className="summary-legend">
          <span><span className="legend-dot" style={{ background: "#c77a28" }} /> Close</span>
          <span><span className="legend-dot" style={{ background: "#3a6fb5" }} /> Off track</span>
          <span><span className="legend-dot" style={{ background: "#b59f3b" }} /> Hint</span>
          <span><span className="legend-dot" style={{ background: "#538d4e" }} /> Solved</span>
        </div>
        {state.trailString && (
          <div className="share-row">
            <pre className="share-text">{state.trailString}</pre>
            <button className="share-btn" onClick={handleCopy}>
              {copied ? "Copied!" : "Copy"}
            </button>
          </div>
        )}
      </div>

      {/* ── Medals Box ─────────────────────────────────────── */}
      {state.medals.length > 0 && (
        <div className="summary-box medals-box">
          <h2 className="box-heading">Medals Earned</h2>
          <div className="medals-row">
            {state.medals.map((m) => (
              <div key={m.id} className="medal" title={m.description}>
                <span className="medal-icon">{m.icon}</span>
                <span className="medal-name">{m.name}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* ── Answer Key Box ─────────────────────────────────── */}
      {state.answerKey && (
        <div className="summary-box answer-box">
          <h2 className="box-heading">Answer Key</h2>
          <p className="box-body">{state.answerKey}</p>
        </div>
      )}

      {/* ── AI Summary Box ─────────────────────────────────── */}
      {state.summaryFeedback && (
        <div className="summary-box feedback-box">
          <h2 className="box-heading">Summary</h2>
          <p className="box-body">{state.summaryFeedback}</p>
        </div>
      )}

      <button className="summary-play-again" onClick={() => dispatch({ type: "RESET" })}>
        Play Again
      </button>
    </div>
  );
}
