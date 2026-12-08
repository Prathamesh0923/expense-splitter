"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useEffect, useState } from "react";
import { api, Group } from "../lib/api";

const CURRENCIES = ["USD", "EUR", "GBP", "INR", "CAD", "AUD"];

export default function Home() {
  const router = useRouter();
  const [groups, setGroups] = useState<Group[]>([]);
  const [name, setName] = useState("");
  const [currency, setCurrency] = useState("USD");
  const [people, setPeople] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api<Group[]>("/groups").then(setGroups, (e) => setError(e.message));
  }, []);

  async function create(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    try {
      const members = people.split(",").map((p) => p.trim()).filter(Boolean);
      const group = await api<Group>("/groups", "POST", { name, currency, members });
      router.push(`/groups/${group.id}`);
    } catch (e) {
      setError((e as Error).message);
      setBusy(false);
    }
  }

  return (
    <>
      <h1>Expense Splitter</h1>
      {error && <p className="error" role="alert">{error}</p>}
      <section>
        <h2>New group</h2>
        <form onSubmit={create} className="stack">
          <input required maxLength={80} placeholder="Group name" value={name} onChange={(e) => setName(e.target.value)} />
          <input placeholder="Members, comma separated (Ana, Ben, Cy)" value={people} onChange={(e) => setPeople(e.target.value)} />
          <select aria-label="Currency" value={currency} onChange={(e) => setCurrency(e.target.value)}>
            {CURRENCIES.map((c) => <option key={c}>{c}</option>)}
          </select>
          <button disabled={busy}>Create group</button>
        </form>
      </section>
      <section>
        <h2>Your groups</h2>
        <ul>
          {groups.map((g) => (
            <li key={g.id}>
              <Link href={`/groups/${g.id}`}>{g.name}</Link>
              <small>{g.currency}</small>
            </li>
          ))}
        </ul>
        {!groups.length && <small>No groups yet.</small>}
      </section>
    </>
  );
}
