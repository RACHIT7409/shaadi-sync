import type { Issue } from "../types";

export function ErrorBox({ message, issues }: { message: string; issues?: Issue[] }) {
  return (
    <div className="callout callout-bad" role="alert">
      <div>
        <strong>{message}</strong>
        {issues && issues.length > 0 && (
          <div className="issues-wrap">
            <table className="issues">
              <thead><tr><th>Row</th><th>Column</th><th>What to fix</th></tr></thead>
              <tbody>
                {issues.slice(0, 50).map((i, n) => (
                  <tr key={n}><td>{i.row ?? "File"}</td><td><code>{i.column}</code></td><td>{i.message}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {issues && issues.length > 50 && <p>And {issues.length - 50} more problems.</p>}
      </div>
    </div>
  );
}
