import { useEffect, useState } from "react";
import { TRAIL_COLORS } from "../../utils/constants";
import "./Tile.css";

export default function Tile({ value, index, isNew }) {
  const [flipped, setFlipped] = useState(false);

  useEffect(() => {
    if (value && isNew) {
      const timer = setTimeout(() => setFlipped(true), index * 150);
      return () => clearTimeout(timer);
    }
    if (value && !isNew) {
      setFlipped(true);
    }
  }, [value, isNew, index]);

  const color = TRAIL_COLORS[value] || "transparent";

  return (
    <div className="tile">
      <div className={`tile-inner ${flipped ? "flipped" : ""}`}>
        <div className="tile-front" />
        <div className="tile-back" style={{ backgroundColor: color }} />
      </div>
    </div>
  );
}
