import { useRef, useEffect } from "react";
import Tile from "../shared/Tile";
import "./TrailBar.css";

export default function TrailBar({ trail, maxAttempts }) {
  const prevLen = useRef(0);

  useEffect(() => {
    prevLen.current = trail.length;
  }, [trail.length]);

  const tiles = [];
  for (let i = 0; i < maxAttempts; i++) {
    const value = trail[i] || null;
    const isNew = i >= prevLen.current && i < trail.length;
    tiles.push(<Tile key={i} value={value} index={i} isNew={isNew} />);
  }

  return (
    <div className="trail-bar">
      {tiles}
    </div>
  );
}
