"use client";

import { FormEvent, useState } from "react";
import { Expense, Member, SplitType, today } from "../../../lib/api";
import { splitHint } from "../../../lib/money.mjs";

type Props = {
  members: Member[];
  editing: Expense | null;
  onSave: (body: object) => Promise<boolean>;
  onCancel: () => void;
};

/** The parent remounts this (via `key`) when `editing` changes, which resets the fields. */
export default function ExpenseForm({ members, editing, onSave, onCancel }: Props) {
  const [description, setDescription] = useState(editing?.description ?? "");
  const [amount, setAmount] = useState(editing?.amount ?? "");
  const [date, setDate] = useState(editing?.date ?? today());
  const [payer, setPayer] = useState(editing?.paid_by ?? 0);
  const [type, setType] = useState<SplitType>(editing?.split_type ?? "equal");
  // For a new expense everyone is included, including people added later.
  const [excluded, setExcluded] = useState<number[]>(() =>
    editing ? members.filter((m) => !editing.shares.some((s) => s.member === m.id)).map((m) => m.id) : [],
  );
  const [values, setValues] = useState<Record<number, string>>(() =>
    Object.fromEntries((editing?.shares ?? []).map((s) => [s.member, s.value])),
  );
  const [busy, setBusy] = useState(false);

  const paidBy = members.some((m) => m.id === payer) ? payer : members[0]?.id;
  const included = members.filter((m) => !excluded.includes(m.id));

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    const saved = await onSave({
      description,
      amount,
      date,
      paid_by: paidBy,
      split_type: type,
      participants: included.map((m) => ({ member: m.id, value: values[m.id] ?? "" })),
    });
    setBusy(false);
    if (saved && !editing) {
      setDescription("");
      setAmount("");
      setValues({});
    }
  }

  return (
    <form onSubmit={submit} className="stack">
      <input required maxLength={140} placeholder="Description" value={description} onChange={(e) => setDescription(e.target.value)} />
      <div className="row">
        <input required inputMode="decimal" placeholder="Amount" value={amount} onChange={(e) => setAmount(e.target.value)} />
        <input type="date" required aria-label="Date" value={date} onChange={(e) => setDate(e.target.value)} />
        <label>
          Paid by{" "}
          <select value={paidBy} onChange={(e) => setPayer(Number(e.target.value))}>
            {members.map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
          </select>
        </label>
        <label>
          Split{" "}
          <select value={type} onChange={(e) => { setType(e.target.value as SplitType); setValues({}); }}>
            <option value="equal">equally</option>
            <option value="exact">by exact amounts</option>
            <option value="percentage">by percentage</option>
            <option value="shares">by shares</option>
          </select>
        </label>
      </div>
      <ul>
        {members.map((m) => {
          const on = !excluded.includes(m.id);
          return (
            <li key={m.id}>
              <label>
                <input
                  type="checkbox"
                  checked={on}
                  onChange={() => setExcluded(on ? [...excluded, m.id] : excluded.filter((x) => x !== m.id))}
                />{" "}
                {m.name}
              </label>
              {type !== "equal" && on && (
                <input
                  required
                  inputMode="decimal"
                  aria-label={`${type} for ${m.name}`}
                  placeholder={type === "percentage" ? "%" : type}
                  value={values[m.id] ?? ""}
                  onChange={(e) => setValues({ ...values, [m.id]: e.target.value })}
                />
              )}
            </li>
          );
        })}
      </ul>
      <small>{splitHint(type, amount, included.map((m) => values[m.id] ?? ""))}</small>
      <div className="row">
        <button disabled={busy || !included.length}>{editing ? "Save changes" : "Add expense"}</button>
        {editing && <button type="button" onClick={onCancel}>Cancel</button>}
      </div>
    </form>
  );
}
