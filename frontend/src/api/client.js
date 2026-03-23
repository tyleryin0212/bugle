import { API_BASE } from "../utils/constants";

export async function fetchDaily() {
  const res = await fetch(`${API_BASE}/daily`);
  if (!res.ok) throw new Error("Failed to fetch daily puzzles");
  return res.json();
}

export async function fetchQuestions(difficulty) {
  const res = await fetch(`${API_BASE}/questions?difficulty=${difficulty}`);
  if (!res.ok) throw new Error("Failed to fetch questions");
  return res.json();
}

export async function createSession(questionId) {
  const res = await fetch(`${API_BASE}/sessions`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question_id: questionId }),
  });
  if (!res.ok) throw new Error("Failed to create session");
  return res.json();
}

export async function getSession(sessionId) {
  const res = await fetch(`${API_BASE}/sessions/${sessionId}`);
  if (!res.ok) throw new Error("Session not found");
  return res.json();
}

export async function submitTurn(sessionId, input) {
  const res = await fetch(`${API_BASE}/sessions/${sessionId}/turn`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ input }),
  });
  if (!res.ok) throw new Error("Failed to submit turn");
  return res.json();
}
