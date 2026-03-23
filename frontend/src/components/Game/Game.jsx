import { useCallback, useRef } from "react";
import { useGame } from "../../context/GameContext";
import { submitTurn } from "../../api/client";
import QuestionPanel from "./QuestionPanel";
import HintPanel from "./HintPanel";
import TrailBar from "./TrailBar";
import Timer from "./Timer";
import ChatWindow from "./ChatWindow";
import "./Game.css";

export default function Game() {
  const { state, dispatch } = useGame();
  const expiredRef = useRef(false);

  const handleTurn = useCallback(async (input) => {
    dispatch({ type: "SET_LOADING", payload: true });
    try {
      const result = await submitTurn(state.sessionId, input);
      result._userInput = input === "hint" ? "Requested a hint" : input;

      if (result.is_over) {
        dispatch({ type: "END_GAME", payload: result });
      } else {
        dispatch({ type: "ADD_TURN", payload: result });
      }
    } catch {
      dispatch({ type: "SET_LOADING", payload: false });
    }
  }, [state.sessionId, dispatch]);

  const handleExpired = useCallback(() => {
    if (expiredRef.current) return;
    expiredRef.current = true;
    handleTurn("");
  }, [handleTurn]);

  return (
    <div className="game">
      <div className="game-top">
        <QuestionPanel question={state.question} />
        <HintPanel hints={state.unlockedHints} />
      </div>

      <div className="game-middle">
        <TrailBar trail={state.trail} maxAttempts={state.maxAttempts} />
        <Timer
          timeLimit={state.timeLimit}
          isRunning={!state.isOver}
          onExpired={handleExpired}
        />
        <div className="game-attempts">
          {state.attemptsRemaining} / {state.maxAttempts} attempts remaining
        </div>
      </div>

      <div className="game-bottom">
        <ChatWindow
          messages={state.messages}
          loading={state.loading}
          isOver={state.isOver}
          onSubmit={(input) => handleTurn(input)}
          onHint={() => handleTurn("hint")}
        />
      </div>
    </div>
  );
}
