export interface EventSummary { event_id: string; name: string; created_at: string }

export interface TableT {
  table_id: string; name: string; capacity: number;
  warm: boolean; accessible: boolean; location: string;
}

export interface GuestT {
  guest_id: string; name: string; group: string;
  elderly: boolean; wheelchair: boolean; keep_apart: string[];
  preferred_location: string; pinned_table: string | null;
}

export interface EventDetail {
  event_id: string; name: string; created_at: string;
  current_plan: number; active_job: string | null;
  tables: TableT[]; guests: GuestT[]; seats: number;
}

export interface Issue { row: number | null; column: string; code: string; message: string }

export interface Score {
  cost: number; groups_split: number; elders_not_warm: number;
  preferences_unmet: number; guests_moved: number;
}

export interface Moved { guest_id: string; name: string; from: string; to: string }

export interface JobT {
  job_id: string; mode: "solve" | "replan";
  status: "running" | "done" | "infeasible" | "failed";
  created_at: string; finished_at?: string | null;
  result?: {
    mode?: string; plan_version?: number; score?: Score; moved?: number;
    reasons?: string[]; error?: string;
  };
}

export interface PlanTable extends TableT { guests: GuestT[] }

export interface PlanT {
  version: number; mode: string; created_at: string;
  tables: PlanTable[]; unseated: GuestT[]; out_of_date: boolean;
  score: Score;
  unmet: {
    groups_split: { group: string; size: number; tables: string[] }[];
    elders_not_warm: string[]; preferences_unmet: string[];
  };
  moved: Moved[];
  stats: { iterations: number; seconds: number; guests: number; tables: number };
}

export interface NewTable {
  name: string; capacity: number; warm: boolean; accessible: boolean; location: string;
  table_id?: string;
}

export interface NewGuest {
  name: string; group: string; elderly: boolean; wheelchair: boolean;
  keep_apart: string[]; preferred_location: string;
}
