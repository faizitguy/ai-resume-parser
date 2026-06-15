// Decorative floating color glows + grain overlay. Purely visual.
export default function Background() {
  return (
    <>
      <div className="bg-glows" aria-hidden="true">
        <div className="blob b1" />
        <div className="blob b2" />
        <div className="blob b3" />
      </div>
      <div className="grain" aria-hidden="true" />
    </>
  );
}
