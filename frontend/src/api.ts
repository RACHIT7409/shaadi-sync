import type {
  EventDetail, EventSummary, GuestT, Issue, JobT, NewGuest, NewTable, PlanT, TableT,
} from "./types";

import { API_URL } from "./config";
import { getAuthConfig, getIdToken, signOut } from "./auth";

export { API_URL };

export class ApiError extends Error {
  status: number;
  errors: Issue[];
  constructor(status: number, message: string, errors: Issue[] = []) {
    super(message);
    this.status = status;
    this.errors = errors;
  }
}

async function request<T>(method: string, path: string, body?: unknown, open = false): Promise<T> {
  const headers: Record<string, string> = {};
  if (body !== undefined) headers["content-type"] = "application/json";
  let authOn = false;
  if (!open) {
    authOn = !!(await getAuthConfig().catch(() => ({ clientId: "" }))).clientId;
    if (authOn) {
      const token = await getIdToken();
      if (!token) throw new ApiError(401, "Please sign in to continue.");
      headers.authorization = `Bearer ${token}`;
    }
  }
  const send = () => fetch(`${API_URL}${path}`, {
    method, headers, body: body === undefined ? undefined : JSON.stringify(body),
  });
  let res: Response;
  try {
    res = await send();
    if (res.status === 401 && authOn) {
      // The token may have expired in the meantime: refresh once and retry.
      const fresh = await getIdToken(true);
      if (!fresh) {
        signOut();
        throw new ApiError(401, "Your session ended. Please sign in again.");
      }
      headers.authorization = `Bearer ${fresh}`;
      res = await send();
    }
  } catch (e) {
    if (e instanceof ApiError) throw e;
    throw new ApiError(0, "Can't reach the server. Check your internet connection and try again.");
  }
  let data: any = null;
  try {
    data = await res.json();
  } catch {
    /* empty or non-JSON body */
  }
  if (res.status === 401 && authOn) {
    signOut();
    throw new ApiError(401, "Your session ended. Please sign in again.");
  }
  if (!res.ok) {
    throw new ApiError(res.status, data?.error ?? data?.message ?? `Request failed (${res.status}).`, data?.errors ?? []);
  }
  return data as T;
}

export const api = {
  listEvents: () => request<{ events: EventSummary[] }>("GET", "/events"),
  createEvent: (name: string, tables: NewTable[]) =>
    request<{ event_id: string; name: string; tables: TableT[] }>("POST", "/events", { name, tables }),
  getEvent: (id: string) => request<EventDetail>("GET", `/events/${id}`),
  putTables: (id: string, tables: NewTable[]) =>
    request<{ tables: TableT[] }>("PUT", `/events/${id}/tables`, { tables }),
  importCsvText: (id: string, csv: string) =>
    request<{ guests: number; warnings: string[] }>("POST", `/events/${id}/guests/import`, { csv }),
  importCsvKey: (id: string, key: string) =>
    request<{ guests: number; warnings: string[] }>("POST", `/events/${id}/guests/import`, { key }),
  uploadUrl: (id: string) =>
    request<{ url: string; key: string; content_type: string; max_bytes: number }>(
      "POST", `/events/${id}/upload-url`, {}),
  addGuests: (id: string, guests: NewGuest[]) =>
    request<{ added: GuestT[] }>("POST", `/events/${id}/guests`, { guests }),
  deleteGuest: (id: string, guestId: string) =>
    request<{ removed: string }>("DELETE", `/events/${id}/guests/${guestId}`),
  pin: (id: string, guestId: string, tableId: string | null) =>
    request("PUT", `/events/${id}/guests/${guestId}/pin`, { table_id: tableId }),
  keepApart: (id: string, a: string, b: string) =>
    request("POST", `/events/${id}/keep-apart`, { guest_a: a, guest_b: b }),
  solve: (id: string, mode: "solve" | "replan") =>
    request<{ job_id: string }>("POST", `/events/${id}/solve`, { mode }),
  job: (id: string, jobId: string) => request<JobT>("GET", `/events/${id}/jobs/${jobId}`),
  plan: (id: string) => request<PlanT>("GET", `/events/${id}/plan`),
  find: (id: string, q: string) =>
    request<{ event: string; matches: { name: string; table: string }[]; more: boolean }>(
      "GET", `/find?event_id=${encodeURIComponent(id)}&q=${encodeURIComponent(q)}`, undefined, true),
};

/** Upload a CSV: straight to S3 with a presigned URL, falling back to sending the text. */
export async function uploadGuestCsv(eventId: string, file: File) {
  if (file.size > 1_000_000) {
    throw new ApiError(400, "File exceeds 1 MB (1,000,000 bytes).");
  }
  try {
    const { url, key, content_type } = await api.uploadUrl(eventId);
    const put = await fetch(url, { method: "PUT", headers: { "content-type": content_type }, body: file });
    if (!put.ok) throw new Error(`S3 upload failed (${put.status})`);
    return await api.importCsvKey(eventId, key);
  } catch (err) {
    if (err instanceof ApiError && err.status === 400) throw err;   // a real validation error
    return api.importCsvText(eventId, await file.text());
  }
}

export function sleep(ms: number) {
  return new Promise((r) => setTimeout(r, ms));
}
