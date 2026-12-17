import { useEffect, useState } from "react";

const SOLVE_STEPS = [
  "Checking seats and accessible tables",
  "Seating wheelchair users at accessible tables",
  "Keeping feuding guests at separate tables",
  "Seating families together",
  "Moving elders close to the heaters",
  "Polishing the plan",
];
const REPLAN_STEPS = [
  "Keeping everyone where they already sit",
  "Finding seats for new guests",
  "Fixing any new keep-apart rules",
  "Moving as few people as possible",
];

/** Full-panel progress shown while a solve or re-plan job runs. */
export function SolveOverlay({ mode }: { mode: "solve" | "replan" }) {
  const steps = mode === "replan" ? REPLAN_STEPS : SOLVE_STEPS;
  const [n, setN] = useState(0);
  useEffect(() => {
    setN(0);
    const t = setInterval(() => setN((x) => Math.min(x + 1, steps.length - 1)), 700);
    return () => clearInterval(t);
  }, [mode, steps.length]);
  return (
    <div className="solve-overlay" role="status" aria-live="polite">
      <div className="solve-card">
        <div className="solve-lamp" aria-hidden><span /></div>
        <h3>{mode === "replan" ? "Re-planning" : "Building the seating plan"}</h3>
        <ol className="solve-steps">
          {steps.map((s, i) => (
            <li key={s} className={i < n ? "done" : i === n ? "now" : ""}>{s}</li>
          ))}
        </ol>
      </div>
    </div>
  );
}
