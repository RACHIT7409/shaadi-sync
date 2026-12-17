/** Marigold mark: the brand symbol, drawn as petals around a centre. */
export function Mark({ size = 26 }: { size?: number }) {
  const petals = Array.from({ length: 10 }, (_, i) => (i / 10) * Math.PI * 2);
  return (
    <svg width={size} height={size} viewBox="0 0 40 40" aria-hidden className="mark">
      {petals.map((a, i) => (
        <ellipse key={i} cx={20 + 11 * Math.cos(a)} cy={20 + 11 * Math.sin(a)} rx="6" ry="4.2"
          transform={`rotate(${(a * 180) / Math.PI} ${20 + 11 * Math.cos(a)} ${20 + 11 * Math.sin(a)})`}
          fill={i % 2 ? "#f2a516" : "#f7bd3c"} />
      ))}
      <circle cx="20" cy="20" r="7" fill="#c8481c" />
    </svg>
  );
}
