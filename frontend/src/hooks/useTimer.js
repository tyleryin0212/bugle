import { useState, useEffect, useRef } from "react";

export function useTimer(timeLimit, isRunning) {
  const [remaining, setRemaining] = useState(timeLimit);
  const startRef = useRef(null);

  useEffect(() => {
    setRemaining(timeLimit);
    startRef.current = null;
  }, [timeLimit]);

  useEffect(() => {
    if (!isRunning || timeLimit <= 0) return;

    if (!startRef.current) {
      startRef.current = Date.now();
    }

    const tick = () => {
      const elapsed = (Date.now() - startRef.current) / 1000;
      const left = Math.max(0, timeLimit - elapsed);
      setRemaining(left);
    };

    const id = setInterval(tick, 250);
    return () => clearInterval(id);
  }, [isRunning, timeLimit]);

  const minutes = Math.floor(remaining / 60);
  const seconds = Math.floor(remaining % 60);
  const isExpired = remaining <= 0 && isRunning;
  const isWarning = remaining > 0 && remaining <= 60;

  return { remaining, minutes, seconds, isExpired, isWarning };
}
