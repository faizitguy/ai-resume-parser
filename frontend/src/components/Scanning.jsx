import { useEffect, useState } from "react";

const STEPS = [
  "Extracting text from the document",
  "Understanding the layout",
  "Identifying work experience",
  "Organizing skills & education",
  "Structuring the final result",
];

// Cinematic "scanning the document" affordance shown while the AI works.
export default function Scanning() {
  const [step, setStep] = useState(0);

  useEffect(() => {
    const id = setInterval(() => setStep((s) => (s + 1) % STEPS.length), 1500);
    return () => clearInterval(id);
  }, []);

  return (
    <div className="scan">
      <div className="doc">
        <div className="sheet">
          {Array.from({ length: 6 }).map((_, i) => (
            <div className="ln" key={i} />
          ))}
          <div className="scanline" />
        </div>
      </div>
      <div className="scan-title">Reading your resume…</div>
      <div className="scan-step">{STEPS[step]}</div>
      <div className="dots">
        <span />
        <span />
        <span />
      </div>
    </div>
  );
}
