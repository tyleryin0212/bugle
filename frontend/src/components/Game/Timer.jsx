import { useTimer } from "../../hooks/useTimer";
import "./Timer.css";

export default function Timer({ timeLimit, isRunning, onExpired }) {
  const { minutes, seconds, isExpired, isWarning } = useTimer(timeLimit, isRunning);

  if (isExpired && onExpired) {
    onExpired();
  }

  const cls = [
    "timer",
    isWarning ? "timer--warning" : "",
    isExpired ? "timer--expired" : "",
  ].join(" ");

  return (
    <div className={cls}>
      {String(minutes).padStart(2, "0")}:{String(seconds).padStart(2, "0")}
    </div>
  );
}
