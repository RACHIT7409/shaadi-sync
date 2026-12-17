import type { GuestT } from "../types";

export function GuestBadges({ g, moved }: { g: GuestT; moved?: boolean }) {
  return (
    <span className="badges">
      {g.elderly && <span className="chip chip-elder">elderly</span>}
      {g.wheelchair && <span className="chip chip-wheel">wheelchair</span>}
      {g.pinned_table && <span className="chip chip-pin">pinned</span>}
      {g.keep_apart.length > 0 && <span className="chip chip-apart">kept apart from {g.keep_apart.length}</span>}
      {moved && <span className="chip chip-moved">moved</span>}
    </span>
  );
}
