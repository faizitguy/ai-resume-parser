import { useState } from "react";
import Icon from "./Icon.jsx";
import CountUp from "./CountUp.jsx";
import {
  SummaryPanel,
  ExperiencePanel,
  EducationPanel,
  SkillsPanel,
  CertificationsPanel,
} from "./results/ResultPanels.jsx";

// Stagger reveal animations by giving each .reveal an increasing delay.
const stagger = (i) => ({ animationDelay: `${i * 80}ms` });

export default function Results({ result, onReset }) {
  const [copied, setCopied] = useState(false);

  const data = result.data || {};
  const contact = data.contact || {};
  const work = data.work_experience || [];
  const edu = data.education || [];
  const tech = data.skills_technical || [];
  const soft = data.skills_soft || [];
  const certs = data.certifications || [];

  const name = contact.name || "Candidate";
  const topRole = work[0]?.role || "";

  const stats = [
    { n: work.length, l: "Positions" },
    { n: tech.length + soft.length, l: "Skills" },
    { n: edu.length, l: "Education" },
    { n: certs.length, l: "Certifications" },
  ];

  const copyId = () => {
    navigator.clipboard?.writeText(result.document_id || "").then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 1600);
    });
  };

  let delay = 0;

  return (
    <div className="results">
      <div className="res-head reveal" style={stagger(delay++)}>
        <div className="who">
          <h2>{name}</h2>
          {topRole && <div className="role">{topRole}</div>}
          <div className="contact-line">
            {contact.email && (
              <span className="cinfo mono"><Icon name="mail" size={14} /> {contact.email}</span>
            )}
            {contact.phone && (
              <span className="cinfo mono"><Icon name="phone" size={14} /> {contact.phone}</span>
            )}
            {contact.location && (
              <span className="cinfo"><Icon name="pin" size={14} /> {contact.location}</span>
            )}
            {!contact.email && !contact.phone && !contact.location && (
              <span className="cinfo"><Icon name="user" size={14} /> Contact details not found</span>
            )}
          </div>
        </div>
        <button className="btn btn-ghost" onClick={onReset}>
          <Icon name="refresh" size={16} />
          Parse another
        </button>
      </div>

      <div className="stat-row reveal" style={stagger(delay++)}>
        {stats.map((s) => (
          <div className="stat" key={s.l}>
            <div className="num"><CountUp value={s.n} /></div>
            <div className="lbl">{s.l}</div>
          </div>
        ))}
      </div>

      <div className="bento">
        <SummaryPanel summary={data.professional_summary} />
        <ExperiencePanel jobs={work} />
        <EducationPanel education={edu} />
        <SkillsPanel technical={tech} soft={soft} />
        <CertificationsPanel certifications={certs} />
      </div>

      <div className="doc-id reveal" style={stagger(delay++)}>
        <span className="lbl2">Saved as</span>
        <code>{result.document_id}</code>
        <button className="copy" onClick={copyId}>
          <Icon name="copy" size={14} />
          {copied ? "Copied" : "Copy ID"}
        </button>
        <span className="lbl2" style={{ marginLeft: "auto", opacity: 0.8 }}>
          Re-fetch any time via the API
        </span>
      </div>
    </div>
  );
}
