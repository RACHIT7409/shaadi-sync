/** Hero illustration: a night shamiana seen from above; heater tables warm up one by one on load. */
export function HeroHall() {
  const tables = [
    [70, 92, true], [150, 92, true], [230, 92, true], [310, 92, false],
    [70, 172, true], [150, 172, true], [230, 172, false], [310, 172, false],
    [70, 252, false], [150, 252, true], [230, 252, false], [310, 252, false],
  ] as const;
  return (
    <svg viewBox="0 0 380 300" className="hero-hall" role="img" aria-label="A wedding tent at night, seen from above, with tables near the heaters glowing warm">
      <defs>
        <radialGradient id="hero-glow">
          <stop offset="0%" stopColor="#f2a516" stopOpacity="0.7" />
          <stop offset="55%" stopColor="#f2a516" stopOpacity="0.16" />
          <stop offset="100%" stopColor="#f2a516" stopOpacity="0" />
        </radialGradient>
      </defs>
      <path d="M20 40 Q190 0 360 40" className="hh-garland" />
      {Array.from({ length: 15 }, (_, i) => {
        const t = i / 14, x = 20 + 340 * t, y = 40 - 34 * 4 * t * (1 - t) * 0.92;
        return <circle key={i} cx={x} cy={y + 5} r="4.2" className={i % 2 ? "hh-flower" : "hh-flower alt"} />;
      })}
      <rect x="20" y="54" width="340" height="232" rx="14" className="hh-floor" />
      {tables.map(([x, y, warm], i) => (
        <g key={i}>
          {warm && <circle cx={x} cy={y} r="44" fill="url(#hero-glow)" className="hh-glow" style={{ animationDelay: `${0.25 + i * 0.12}s` }} />}
          <circle cx={x} cy={y} r="18" className={warm ? "hh-top warm" : "hh-top"} />
          {Array.from({ length: 8 }, (_, k) => {
            const a = (k / 8) * Math.PI * 2;
            return <circle key={k} cx={x + 27 * Math.cos(a)} cy={y + 27 * Math.sin(a)} r="4.6"
              className={k === 2 && warm ? "hh-seat elder" : "hh-seat"} />;
          })}
        </g>
      ))}
    </svg>
  );
}
