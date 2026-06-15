import { useRef, useState } from "react";
import Icon from "./Icon.jsx";

const ALLOWED = [".pdf", ".docx", ".doc"];
const MAX_BYTES = 5 * 1024 * 1024;

function formatSize(b) {
  if (b < 1024) return `${b} B`;
  if (b < 1048576) return `${(b / 1024).toFixed(1)} KB`;
  return `${(b / 1048576).toFixed(2)} MB`;
}

/**
 * Upload surface: drag-and-drop / browse, selected-file chip, and the
 * "Extract" action. Validates type & size client-side before calling onExtract.
 */
export default function UploadCard({ onExtract, initialError = "" }) {
  const inputRef = useRef(null);
  const [file, setFile] = useState(null);
  const [dragging, setDragging] = useState(false);
  const [error, setError] = useState("");

  // Client-side validation error takes priority; otherwise surface any error
  // passed down from a failed server request.
  const shownError = error || initialError;

  function selectFile(f) {
    if (!f) return;
    const name = f.name.toLowerCase();
    if (!ALLOWED.some((ext) => name.endsWith(ext))) {
      setError("Unsupported file. Please choose a PDF or Word (.docx) resume.");
      return;
    }
    if (f.size > MAX_BYTES) {
      setError("File too large. The maximum size is 5 MB.");
      return;
    }
    setError("");
    setFile(f);
  }

  function clearFile(e) {
    e?.stopPropagation();
    setFile(null);
    setError("");
    if (inputRef.current) inputRef.current.value = "";
  }

  function onDrop(e) {
    e.preventDefault();
    setDragging(false);
    if (e.dataTransfer.files.length) selectFile(e.dataTransfer.files[0]);
  }

  return (
    <div className="drop">
      <div
        className={`dropzone${dragging ? " drag" : ""}`}
        role="button"
        tabIndex={0}
        aria-label="Upload a resume"
        onClick={() => inputRef.current?.click()}
        onKeyDown={(e) => {
          if (e.key === "Enter" || e.key === " ") {
            e.preventDefault();
            inputRef.current?.click();
          }
        }}
        onDragEnter={(e) => { e.preventDefault(); setDragging(true); }}
        onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
        onDragLeave={(e) => {
          e.preventDefault();
          if (!e.currentTarget.contains(e.relatedTarget)) setDragging(false);
        }}
        onDrop={onDrop}
      >
        <div className="dz-icon"><Icon name="upload" /></div>
        <div className="dz-title">Drop your resume here</div>
        <div className="dz-hint">
          or <b>browse files</b> from your computer
        </div>
        <div className="dz-formats">
          <span className="fmt">PDF</span>
          <span className="fmt">DOCX</span>
          <span className="fmt">DOC</span>
        </div>
      </div>

      <input
        ref={inputRef}
        type="file"
        accept=".pdf,.docx,.doc"
        hidden
        onChange={(e) => selectFile(e.target.files[0])}
      />

      {file && (
        <div className="filebar">
          <div className="file-ic"><Icon name="file" size={20} /></div>
          <div className="file-meta">
            <div className="file-name">{file.name}</div>
            <div className="file-size">{formatSize(file.size)}</div>
          </div>
          <button className="file-x" aria-label="Remove file" onClick={clearFile}>
            <Icon name="x" size={16} />
          </button>
        </div>
      )}

      <div className="actions">
        <button
          className="btn"
          disabled={!file}
          onClick={() => file && onExtract(file)}
        >
          <span className="sheen" />
          <Icon name="sparkle" size={18} />
          Extract data
        </button>
      </div>

      {shownError && (
        <div className="err">
          <b>Heads up.</b> {shownError}
        </div>
      )}
    </div>
  );
}
