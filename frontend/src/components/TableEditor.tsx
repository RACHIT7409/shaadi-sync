import type { NewTable } from "../types";

export function generateTables(count: number, capacity: number, warm: number, accessible: number): NewTable[] {
  const tables: NewTable[] = [];
  const step = accessible > 0 ? Math.max(1, Math.floor(count / accessible)) : 0;
  let accLeft = accessible;
  for (let i = 1; i <= count; i++) {
    const isAcc = accLeft > 0 && step > 0 && (i - 1) % step === 0;
    if (isAcc) accLeft--;
    tables.push({ name: `Table ${i}`, capacity, warm: i <= warm, accessible: isAcc, location: "" });
  }
  return tables;
}

export function TableEditor({ tables, onChange }: { tables: NewTable[]; onChange: (t: NewTable[]) => void }) {
  const update = (i: number, patch: Partial<NewTable>) =>
    onChange(tables.map((t, n) => (n === i ? { ...t, ...patch } : t)));
  return (
    <div className="table-wrap tall">
      <table className="data">
        <thead>
          <tr><th>Table</th><th>Seats</th><th>Warm</th><th>Wheelchair access</th><th>Location</th><th><span className="sr-only">Remove</span></th></tr>
        </thead>
        <tbody>
          {tables.map((t, i) => (
            <tr key={i}>
              <td><input value={t.name} onChange={(e) => update(i, { name: e.target.value })} aria-label={`Name of table ${i + 1}`} /></td>
              <td>
                <input type="number" min={1} max={2000} value={t.capacity} className="input-num"
                  onChange={(e) => update(i, { capacity: Math.max(0, parseInt(e.target.value || "0", 10)) })}
                  aria-label={`Seats at ${t.name}`} />
              </td>
              <td><label className="toggle"><input type="checkbox" checked={t.warm} onChange={(e) => update(i, { warm: e.target.checked })} /><span aria-hidden /><span className="sr-only">Warm</span></label></td>
              <td><label className="toggle"><input type="checkbox" checked={t.accessible} onChange={(e) => update(i, { accessible: e.target.checked })} /><span aria-hidden /><span className="sr-only">Wheelchair access</span></label></td>
              <td><input value={t.location} placeholder="near stage" onChange={(e) => update(i, { location: e.target.value })} aria-label={`Location of ${t.name}`} /></td>
              <td>
                <button className="icon-btn" aria-label={`Remove ${t.name}`} onClick={() => onChange(tables.filter((_, n) => n !== i))}
                  disabled={tables.length <= 1}>×</button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <button className="add-row" onClick={() => onChange([...tables, {
        name: `Table ${tables.length + 1}`, capacity: tables.at(-1)?.capacity ?? 8,
        warm: false, accessible: false, location: "" }])}>+ Add a table</button>
    </div>
  );
}
