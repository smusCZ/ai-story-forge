"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { api } from "@/lib/api";

export default function SeriesDetailPage() {
  const params = useParams();
  const seriesId = params.id as string;

  const [series, setSeries] = useState<any>(null);
  const [characters, setCharacters] = useState<any[]>([]);
  const [stories, setStories] = useState<any[]>([]);
  const [error, setError] = useState("");
  const [form, setForm] = useState({
    name: "",
    role: "protagonist",
    appearance_text: "",
    backstory: "",
    personality: "",
    consistency_rules: "",
  });

  const load = async () => {
    try {
      const [s, chars, st] = await Promise.all([
        api.getSeries(seriesId),
        api.listCharacters(seriesId),
        api.listStories(seriesId),
      ]);
      setSeries(s);
      setCharacters(chars);
      setStories(st);
    } catch (e: any) {
      setError(e.message);
    }
  };

  useEffect(() => { load(); }, [seriesId]);

  const createCharacter = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      await api.createCharacter(seriesId, {
        name: form.name,
        role: form.role,
        appearance_text: form.appearance_text || undefined,
        backstory: form.backstory || undefined,
        personality: form.personality ? { notes: form.personality } : {},
        consistency_rules: form.consistency_rules
          ? { rules: form.consistency_rules }
          : {},
      });
      setForm({ name: "", role: "protagonist", appearance_text: "", backstory: "", personality: "", consistency_rules: "" });
      load();
    } catch (err: any) {
      setError(err.message);
    }
  };

  if (!series && !error) return <p className="muted">Načítám…</p>;

  return (
    <div>
      <p className="meta"><a href="/series">← Série</a></p>
      <h1>{series?.name}</h1>
      <p className="muted">{series?.description || "Bez popisu"}</p>
      {error && <p className="error">{error}</p>}

      <h2>Character Anchors ({characters.length})</h2>
      <div className="grid grid-2">
        {characters.map((c) => (
          <div key={c.id} className="card">
            <h3>{c.name}</h3>
            <p className="meta"><span className="badge">{c.role || "—"}</span></p>
            <p className="meta">{c.appearance_text || ""}</p>
          </div>
        ))}
      </div>

      <div className="card" style={{ maxWidth: 520, marginTop: "1rem" }}>
        <h3>Přidat postavu</h3>
        <form className="form" onSubmit={createCharacter}>
          <div>
            <label>Jméno</label>
            <input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required />
          </div>
          <div>
            <label>Role</label>
            <select value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })}>
              <option value="protagonist">Protagonista</option>
              <option value="antagonist">Antagonista</option>
              <option value="supporting">Supporting</option>
            </select>
          </div>
          <div>
            <label>Vzhled</label>
            <textarea value={form.appearance_text} onChange={(e) => setForm({ ...form, appearance_text: e.target.value })} />
          </div>
          <div>
            <label>Osobnost</label>
            <textarea value={form.personality} onChange={(e) => setForm({ ...form, personality: e.target.value })} />
          </div>
          <div>
            <label>Consistency rules (co postava NIKDY neudělá)</label>
            <textarea value={form.consistency_rules} onChange={(e) => setForm({ ...form, consistency_rules: e.target.value })} />
          </div>
          <button className="btn" type="submit">Přidat Character Anchor</button>
        </form>
      </div>

      <h2>Příběhy v této sérii</h2>
      <div className="row" style={{ marginBottom: "1rem" }}>
        <a className="btn" href={`/stories/new?series_id=${seriesId}`}>Nový příběh</a>
      </div>
      {stories.length === 0 ? (
        <div className="empty">Zatím žádné příběhy v této sérii.</div>
      ) : (
        <div className="grid grid-2">
          {stories.map((st) => (
            <a key={st.id} href={`/stories/${st.id}`} className="card">
              <h3>{st.title}</h3>
              <p className="meta">{st.genre?.main} · {st.genre?.tone}</p>
            </a>
          ))}
        </div>
      )}
    </div>
  );
}
