import { createContext, useContext, useReducer } from "react";

const GameContext = createContext(null);

const initialState = {
  screen: "lobby",
  dailyPair: null,
  sessionId: null,
  question: null,
  maxAttempts: 0,
  timeLimit: 0,
  trail: [],
  messages: [],
  unlockedHints: [],
  attemptsRemaining: 0,
  isOver: false,
  solved: false,
  summaryFeedback: null,
  trailString: null,
  answerKey: null,
  medals: [],
  loading: false,
};

function reducer(state, action) {
  switch (action.type) {
    case "SET_DAILY":
      return { ...state, dailyPair: action.payload };

    case "START_SESSION":
      return {
        ...state,
        screen: "game",
        sessionId: action.payload.session_id,
        question: action.payload.question,
        maxAttempts: action.payload.max_attempts,
        timeLimit: action.payload.time_limit,
        attemptsRemaining: action.payload.max_attempts,
        trail: [],
        messages: [],
        unlockedHints: [],
        isOver: false,
        solved: false,
        summaryFeedback: null,
        trailString: null,
        answerKey: null,
        medals: [],
      };

    case "SET_LOADING":
      return { ...state, loading: action.payload };

    case "ADD_TURN": {
      const turn = action.payload;
      const newMessages = [...state.messages];

      if (turn._userInput) {
        newMessages.push({ role: "user", text: turn._userInput });
      }

      if (turn.type === "cheating") {
        newMessages.push({ role: "system", type: "cheating", text: turn.message });
      } else if (turn.type === "hint") {
        newMessages.push({ role: "system", type: "hint", text: turn.hint_text });
      } else if (turn.type === "feedback") {
        newMessages.push({
          role: "system",
          type: "feedback",
          text: turn.message,
          hintText: turn.hint_text || null,
        });
      }

      const newHints = [...state.unlockedHints];
      if (turn.hint_text && !newHints.includes(turn.hint_text)) {
        newHints.push(turn.hint_text);
      }

      return {
        ...state,
        trail: turn.trail || state.trail,
        attemptsRemaining: turn.attempts_remaining,
        messages: newMessages,
        unlockedHints: newHints,
        loading: false,
      };
    }

    case "END_GAME": {
      const turn = action.payload;
      const newMessages = [...state.messages];
      if (turn._userInput) {
        newMessages.push({ role: "user", text: turn._userInput });
      }

      return {
        ...state,
        screen: "summary",
        isOver: true,
        solved: turn.solved,
        trail: turn.trail || state.trail,
        summaryFeedback: turn.summary_feedback,
        trailString: turn.trail_string,
        answerKey: turn.answer_key || null,
        medals: turn.medals || [],
        messages: newMessages,
        loading: false,
      };
    }

    case "RESET":
      return { ...initialState, dailyPair: state.dailyPair };

    default:
      return state;
  }
}

export function GameProvider({ children }) {
  const [state, dispatch] = useReducer(reducer, initialState);
  return (
    <GameContext.Provider value={{ state, dispatch }}>
      {children}
    </GameContext.Provider>
  );
}

export function useGame() {
  return useContext(GameContext);
}
