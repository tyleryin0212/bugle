import { GameProvider, useGame } from "./context/GameContext";
import Lobby from "./components/Lobby/Lobby";
import Game from "./components/Game/Game";
import Summary from "./components/Summary/Summary";
import "./App.css";

function Screens() {
  const { state } = useGame();

  switch (state.screen) {
    case "game":
      return <Game />;
    case "summary":
      return <Summary />;
    default:
      return <Lobby />;
  }
}

export default function App() {
  return (
    <GameProvider>
      <div className="app">
        <Screens />
      </div>
    </GameProvider>
  );
}
