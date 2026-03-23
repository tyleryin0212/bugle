import "./CodeBlock.css";

export default function CodeBlock({ code, language }) {
  return (
    <div className="code-block">
      {language && <span className="code-lang">{language}</span>}
      <pre><code>{code}</code></pre>
    </div>
  );
}
