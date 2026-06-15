import { useState } from "react";
import Background from "./components/Background.jsx";
import Header from "./components/Header.jsx";
import Hero from "./components/Hero.jsx";
import UploadCard from "./components/UploadCard.jsx";
import Scanning from "./components/Scanning.jsx";
import Results from "./components/Results.jsx";
import { uploadResume } from "./api/client.js";

// View states: "upload" → "scanning" → "results" (with "upload" + error on failure).
export default function App() {
  const [view, setView] = useState("upload");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  async function handleExtract(file) {
    setError("");
    setView("scanning");
    try {
      const data = await uploadResume(file);
      setResult(data);
      setView("results");
    } catch (err) {
      setError(err.message || "Something went wrong.");
      setView("upload");
    }
  }

  function reset() {
    setResult(null);
    setError("");
    setView("upload");
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  return (
    <>
      <Background />
      <Header />
      <main className="shell">
        {view !== "results" && <Hero />}

        <section className="stage">
          {view !== "results" && (
            <div className="card">
              {view === "upload" && (
                <UploadCard onExtract={handleExtract} initialError={error} />
              )}
              {view === "scanning" && <Scanning />}
            </div>
          )}

          {view === "results" && result && (
            <Results result={result} onReset={reset} />
          )}
        </section>

        <section id="how" />
      </main>

      <footer className="shell">
        Built with <span className="heart">♥</span> · Parchment · Resume parsing powered by AI
      </footer>
    </>
  );
}
