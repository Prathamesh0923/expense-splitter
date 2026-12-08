export type SplitType = "equal" | "exact" | "percentage" | "shares";
export type Member = { id: number; name: string; balance: string };
export type Expense = {
  id: number;
  description: string;
  amount: string;
  paid_by: number;
  split_type: SplitType;
  date: string;
  shares: { member: number; amount: string; value: string }[];
};
export type Transfer = { from_member: number; to_member: number; amount: string };
export type Payment = Transfer & { id: number; date: string };
export type Group = { id: string; name: string; currency: string };
export type GroupState = Group & {
  members: Member[];
  expenses: Expense[];
  payments: Payment[];
  settlements: Transfer[];
};

/** Flatten Django REST Framework error bodies into one readable line. */
function messages(body: unknown): string[] {
  if (typeof body === "string") return [body];
  if (Array.isArray(body)) return body.flatMap(messages);
  if (body && typeof body === "object") return Object.values(body).flatMap(messages);
  return [];
}

export async function api<T = unknown>(path: string, method = "GET", body?: unknown): Promise<T> {
  const response = await fetch(`/api${path}`, {
    method,
    headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
    cache: "no-store",
  });
  if (response.status === 204) return undefined as T;
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    throw new Error(messages(data).join(" ") || `Request failed (${response.status}).`);
  }
  return data as T;
}

/** Today in the user's own time zone, as YYYY-MM-DD. */
export function today(): string {
  const now = new Date();
  return new Date(now.getTime() - now.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
}
