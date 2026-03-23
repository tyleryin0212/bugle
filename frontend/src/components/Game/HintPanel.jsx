import "./HintPanel.css";

export default function HintPanel({ hints }) {
  return (
    <div className="hint-panel">
      <h3 className="hint-heading">Hints</h3>
      {hints.length === 0 ? (
        <p className="hint-empty">No hints unlocked yet.</p>
      ) : (
        <ul className="hint-list">
          {hints.map((h, i) => (
            <li key={i} className="hint-item">
              <span className="hint-num">{i + 1}</span>
              {h}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
