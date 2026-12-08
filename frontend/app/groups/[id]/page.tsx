"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { FormEvent, useCallback, useEffect, useState } from "react";
import { api, Expense, GroupState, today, Transfer } from "../../../lib/api";
import ExpenseForm from "./ExpenseForm";

export default function GroupPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const base = `/groups/${encodeURIComponent(id)}`;
  const [group, setGroup] = useState<GroupState | null>(null);
  const [editing, setEditing] = useState<Expense | null>(null);
  const [newMember, setNewMember] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => setGroup(await api<GroupState>(base)), [base]);

  useEffect(() => {
    load().catch((e) => setError(e.message));
  }, [load]);

  /** Run a change, then reload. Returns whether the change succeeded. */
  async function run(path: string, method: string, body?: object) {
    setError("");
    setBusy(true);
    try {
      await api(base + path, method, body);
      await load();
      return true;
    } catch (e) {
      setError((e as Error).message);
      return false;
    } finally {
      setBusy(false);
    }
  }

  if (!group) {
    return error ? <p className="error">{error} <Link href="/">Back</Link></p> : <p>Loading…</p>;
  }

  const name = (memberId: number) => group.members.find((m) => m.id === memberId)?.name ?? "?";
  const money = (amount: string) => `${group.currency} ${amount}`;

  async function addMember(event: FormEvent) {
    event.preventDefault();
    if (await run("/members", "POST", { name: newMember })) setNewMember("");
  }

  async function saveExpense(body: object) {
    const saved = editing
      ? await run(`/expenses/${editing.id}`, "PUT", body)
      : await run("/expenses", "POST", body);
    if (saved) setEditing(null);
    return saved;
  }

  async function deleteGroup() {
    if (!window.confirm("Delete this group and all its history?")) return;
    try {
      await api(base, "DELETE");
      router.push("/");
    } catch (e) {
      setError((e as Error).message);
    }
  }

  const markPaid = (transfer: Transfer) => run("/payments", "POST", { ...transfer, date: today() });
  const confirmDelete = (path: string, label: string) => {
    if (window.confirm(`Delete ${label}?`)) run(path, "DELETE");
  };

  return (
    <>
      <p><Link href="/">← All groups</Link></p>
      <h1>{group.name}</h1>
      {error && <p className="error" role="alert">{error}</p>}

      <section>
        <h2>Balances</h2>
        <ul>
          {group.members.map((m) => (
            <li key={m.id}>
              <span>{m.name}</span>
              <span className="row">
                <span className={m.balance.startsWith("-") ? "neg" : m.balance === "0.00" ? "" : "pos"}>
                  {m.balance === "0.00" ? "settled" : m.balance.startsWith("-") ? `owes ${money(m.balance.slice(1))}` : `is owed ${money(m.balance)}`}
                </span>
                <button disabled={busy} aria-label={`Remove ${m.name}`} onClick={() => confirmDelete(`/members/${m.id}`, m.name)}>×</button>
              </span>
            </li>
          ))}
        </ul>
        <form onSubmit={addMember}>
          <input required maxLength={60} placeholder="New member" value={newMember} onChange={(e) => setNewMember(e.target.value)} />
          <button disabled={busy}>Add member</button>
        </form>
      </section>

      <section>
        <h2>Settle up</h2>
        <ul>
          {group.settlements.map((t) => (
            <li key={`${t.from_member}-${t.to_member}`}>
              <span><b>{name(t.from_member)}</b> pays <b>{name(t.to_member)}</b> {money(t.amount)}</span>
              <button disabled={busy} onClick={() => markPaid(t)}>Mark paid</button>
            </li>
          ))}
        </ul>
        {!group.settlements.length && <small>Nothing to settle.</small>}
      </section>

      {group.members.length > 0 && (
        <section>
          <h2>{editing ? "Edit expense" : "Add expense"}</h2>
          <ExpenseForm key={editing?.id ?? "new"} members={group.members} editing={editing} onSave={saveExpense} onCancel={() => setEditing(null)} />
        </section>
      )}

      <section>
        <h2>Expenses</h2>
        <ul>
          {group.expenses.map((x) => (
            <li key={x.id}>
              <span>
                {x.description} — {money(x.amount)}
                <br />
                <small>
                  {x.date}, paid by {name(x.paid_by)}; {x.shares.map((s) => `${name(s.member)} ${s.amount}`).join(", ")}
                </small>
              </span>
              <span className="row">
                <button onClick={() => setEditing(x)}>Edit</button>
                <button disabled={busy} onClick={() => { if (editing?.id === x.id) setEditing(null); confirmDelete(`/expenses/${x.id}`, x.description); }}>Delete</button>
              </span>
            </li>
          ))}
        </ul>
        {!group.expenses.length && <small>No expenses yet.</small>}
        <p><a href={`/api${base}/export.csv`}>Download CSV</a></p>
      </section>

      {group.payments.length > 0 && (
        <section>
          <h2>Payments</h2>
          <ul>
            {group.payments.map((p) => (
              <li key={p.id}>
                <span>{p.date}: {name(p.from_member)} paid {name(p.to_member)} {money(p.amount)}</span>
                <button disabled={busy} onClick={() => confirmDelete(`/payments/${p.id}`, "this payment")}>Undo</button>
              </li>
            ))}
          </ul>
        </section>
      )}

      <button disabled={busy} onClick={deleteGroup}>Delete group</button>
    </>
  );
}
