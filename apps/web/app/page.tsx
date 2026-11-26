"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";

export default function Dashboard() {
  const [series, setSeries] = useState<any[]>([]);
  const [stories, setStories] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([api.listSeries(), api.listStories()])
      .then(([s, st]) => {
        setSeries(s);
        setStories(st);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <p className="muted">Načítám…</p>;

  return (
    <div>
      <h1>Dashboard</h1>
      <p className="muted">AI Story Forge – přehled sérií a příběhů</p>
      {error && <p className="error">{error}</p>}

      <div className="row" style={{ marginBottom: "1.5rem" }}>
        <a className="btn" href="/series">Správa sérií</a>
        <a className="btn btn-ghost" href="/stories">Všechny příběhy</a>
      </div>

      <h2>Série ({series.length})</h2>
      {series.length === 0 ? (
        <div className="empty">Zatím žádné série. <a href="/series">Vytvoř první</a></div>
      ) : (
        <div className="grid grid-2">
          {series.map((s) => (
            <a key={s.id} href={`/series/${s.id}`} className="card">
              <h3>{s.name}</h3>
              <p className="meta">{s.description || "Bez popisu"}</p>
            </a>
          ))}
        </div>
      )}

      <h2>Poslední příběhy ({stories.length})</h2>
      {stories.length === 0 ? (
        <div className="empty">Zatím žádné příběhy.</div>
      ) : (
        <div className="grid grid-2">
          {stories.slice(0, 6).map((st) => (
            <a key={st.id} href={`/stories/${st.id}`} className="card">
              <h3>{st.title}</h3>
              <p className="meta">
                <span className="badge">{st.status}</span>{" "}
                engagement: {(st.engagement_score ?? 0).toFixed(2)}
              </p>
              <p className="meta">
                žánr: {st.genre?.main || "—"} · tón: {st.genre?.tone || "—"}
              </p>
            </a>
          ))}
        </div>
      )}
    </div>
  );
}
