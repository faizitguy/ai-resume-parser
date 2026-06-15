import Icon from "../Icon.jsx";

// Small presentational pieces for each resume section. Each renders a graceful
// empty state so a sparse resume still looks intentional.

function PanelHead({ icon, title, count }) {
  return (
    <div className="panel-h">
      <span className="ic"><Icon name={icon} size={18} /></span>
      <h3>{title}</h3>
      {count != null && <span className="count">{count}</span>}
    </div>
  );
}

export function SummaryPanel({ summary }) {
  if (!summary) return null;
  return (
    <div className="panel col-12 reveal">
      <PanelHead icon="doc" title="Professional Summary" />
      <p className="summary-txt">{summary}</p>
    </div>
  );
}

export function ExperiencePanel({ jobs }) {
  return (
    <div className="panel col-7 reveal">
      <PanelHead icon="briefcase" title="Work Experience" count={jobs.length} />
      {jobs.length ? (
        <div className="timeline">
          {jobs.map((j, i) => (
            <div className="job" key={i}>
              <div className="role">
                {j.role || "Role"}
                {j.company && <> · <span className="co">{j.company}</span></>}
              </div>
              {j.duration && <div className="dur">{j.duration}</div>}
              {j.responsibilities?.length > 0 && (
                <ul>
                  {j.responsibilities.map((r, k) => (
                    <li key={k}>{r}</li>
                  ))}
                </ul>
              )}
            </div>
          ))}
        </div>
      ) : (
        <p className="summary-txt">No work experience detected.</p>
      )}
    </div>
  );
}

export function EducationPanel({ education }) {
  return (
    <div className="panel col-5 reveal">
      <PanelHead icon="cap" title="Education" count={education.length} />
      {education.length ? (
        education.map((e, i) => (
          <div className="edu" key={i}>
            <div className="deg">{e.degree || "—"}</div>
            {e.institution && <div className="inst">{e.institution}</div>}
            {e.year && <div className="yr">{e.year}</div>}
          </div>
        ))
      ) : (
        <p className="summary-txt">No education detected.</p>
      )}
    </div>
  );
}

export function SkillsPanel({ technical, soft }) {
  const total = technical.length + soft.length;
  return (
    <div className="panel col-7 reveal">
      <PanelHead icon="tool" title="Skills" count={total} />
      {total ? (
        <>
          {technical.length > 0 && (
            <div className="skills-group">
              <div className="sg-label">Technical</div>
              <div className="chips">
                {technical.map((s, i) => (
                  <span className="chip" key={i}>{s}</span>
                ))}
              </div>
            </div>
          )}
          {soft.length > 0 && (
            <div className="skills-group">
              <div className="sg-label">Soft skills</div>
              <div className="chips">
                {soft.map((s, i) => (
                  <span className="chip soft" key={i}>{s}</span>
                ))}
              </div>
            </div>
          )}
        </>
      ) : (
        <p className="summary-txt">No skills detected.</p>
      )}
    </div>
  );
}

export function CertificationsPanel({ certifications }) {
  return (
    <div className="panel col-5 reveal">
      <PanelHead icon="award" title="Certifications" count={certifications.length} />
      {certifications.length ? (
        <ul className="certs">
          {certifications.map((c, i) => (
            <li key={i}>
              <span className="badge"><Icon name="award" size={16} /></span>
              <span>{c}</span>
            </li>
          ))}
        </ul>
      ) : (
        <p className="summary-txt">No certifications listed.</p>
      )}
    </div>
  );
}
