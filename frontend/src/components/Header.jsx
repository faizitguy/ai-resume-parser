export default function Header() {
  return (
    <header className="shell">
      <nav className="nav">
        <div className="brand">
          <span className="mark">P</span>
          <span className="name">Parchment</span>
        </div>
        <div className="links">
          <a className="hide-sm" href="#how">How it works</a>
          <a className="pill-link" href="/docs" target="_blank" rel="noreferrer">
            <span className="dot" /> API live
          </a>
        </div>
      </nav>
    </header>
  );
}
