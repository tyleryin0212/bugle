const STORAGE_KEY = "bugle_profile";

function _load() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY)) || {};
  } catch {
    return {};
  }
}

function _save(data) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
}

/** Get or prompt for the player's nickname. */
export function getNickname() {
  const data = _load();
  return data.nickname || null;
}

export function setNickname(name) {
  const data = _load();
  data.nickname = name;
  _save(data);
}

/** Get all earned medals: { [medalId]: { ...medal, earnedAt, questionId } } */
export function getEarnedMedals() {
  const data = _load();
  return data.medals || {};
}

/** Save newly earned medals from a game session. */
export function saveMedals(medals, questionId) {
  const data = _load();
  if (!data.medals) data.medals = {};

  for (const m of medals) {
    // Keep the first time earned (don't overwrite)
    if (!data.medals[m.id]) {
      data.medals[m.id] = {
        ...m,
        questionId,
        earnedAt: new Date().toISOString(),
      };
    }
  }

  _save(data);
}

/** Get list of completed question IDs. */
export function getCompletedQuestions() {
  const data = _load();
  return data.completed || [];
}

/** Mark a question as completed. */
export function markCompleted(questionId) {
  const data = _load();
  if (!data.completed) data.completed = [];
  if (!data.completed.includes(questionId)) {
    data.completed.push(questionId);
  }
  _save(data);
}
