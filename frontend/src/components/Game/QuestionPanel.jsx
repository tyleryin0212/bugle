import { useState } from "react";
import { API_BASE } from "../../utils/constants";
import CodeBlock from "../shared/CodeBlock";
import "./QuestionPanel.css";

export default function QuestionPanel({ question }) {
  const [lightbox, setLightbox] = useState(false);

  if (!question) return null;

  const diagramUrl = question.diagram
    ? `${API_BASE}/${question.diagram}`
    : null;

  return (
    <div className="question-panel">
      <h2 className="question-title">{question.title}</h2>
      <div className="question-meta">
        <span className="badge">{question.difficulty.toUpperCase()}</span>
        <span className="badge">{question.language}</span>
      </div>
      <p className="question-body">{question.body}</p>
      {question.code_snippet && (
        <CodeBlock code={question.code_snippet} language={question.language} />
      )}
      {diagramUrl && (
        <>
          <img
            className="question-diagram"
            src={diagramUrl}
            alt={`${question.title} diagram`}
            onClick={() => setLightbox(true)}
            title="Click to enlarge"
          />
          {lightbox && (
            <div className="diagram-lightbox" onClick={() => setLightbox(false)}>
              <button className="lightbox-close">&times;</button>
              <img
                className="lightbox-img"
                src={diagramUrl}
                alt={`${question.title} diagram`}
              />
            </div>
          )}
        </>
      )}
    </div>
  );
}
