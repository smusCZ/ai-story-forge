"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";

export default function SeriesPage() {
  const [series, setSeries] = useState<any[]>([]);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const load = () =>
    api.listSeries()
      .then(setSeries)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));

  useEffect(() => { load(); }, []);

  const create = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      await api.createSeries({ name, description: description || undefined });
      setName("");
      setDescription("");
      load();
    } catch (err: any) {
      setError(err.message);
    }
  };

  return (
    <div>
      <h1>Série</h1>
      <p className="muted">Série izolují Character Anchors – postavy se nemíchají mezi sériemi.</p>
      {error && <p className="error">{error}</p>}

      <div className="card" style={{ maxWidth: 480 }}>
        <h3>Nová série</h3>
        <form className="form" onSubmit={create}>
          <div>
            <label>Název</label>
            <input value={name} onChange={(e) => setName(e.target.value)} required />
          </div>
          <div>
            <label>Popis (volitelné)</label>
            <textarea value={description} onChange={(e) => setDescription(e.target.value)} />
          </div>
          <button className="btn" type="submit">Vytvořit sérii</button>
        </form>
      </div>

      <h2>Existující série</h2>
      {loading ? (
        <p className="muted">Načítám…</p>
      ) : series.length === 0 ? (
        <div className="empty">Žádné série.</div>
      ) : (
        <div className="grid grid-2">
          {series.map((s) => (
            <a key={s.id} href={`/series/${s.id}`} className="card">
              <h3>{s.name}</h3>
              <p className="meta">{s.description || "—"}</p>
            </a>
          ))}
        </div>
      )}
    </div>
  );
}
