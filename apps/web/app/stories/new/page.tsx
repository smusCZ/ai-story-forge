"use client";

import { useEffect, useState, Suspense } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import { api } from "@/lib/api";

function NewStoryForm() {
  const search = useSearchParams();
  const router = useRouter();
  const presetSeries = search.get("series_id") || "";

  const [seriesList, setSeriesList] = useState<any[]>([]);
  const [form, setForm] = useState({
    series_id: presetSeries,
    title: "",
    main: "",
    secondary: "",
    tone: "",
    tempo: "medium",
    style: "third_person",
    target_chapter_length: "medium",
    notes: "",
  });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    api.listSeries().then(setSeriesList).catch((e) => setError(e.message));
  }, []);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const story = await api.createStory({
        series_id: form.series_id,
        title: form.title,
        genre: {
          main: form.main,
          secondary: form.secondary ? form.secondary.split(",").map((s) => s.trim()) : [],
          tone: form.tone,
          tempo: form.tempo,
          style: form.style,
          target_chapter_length: form.target_chapter_length,
          notes: form.notes || undefined,
        },
      });
      router.push(`/stories/${story.id}`);
    } catch (err: any) {
      setError(err.message);
      setLoading(false);
    }
  };

  return (
    <div>
      <h1>Nový příběh</h1>
      <p className="muted">Žánr a tón jsou povinné – AI z nich vychází od první kapitoly.</p>
      {error && <p className="error">{error}</p>}

      <form className="form" onSubmit={submit}>
        <div>
          <label>Série</label>
          <select
            value={form.series_id}
            onChange={(e) => setForm({ ...form, series_id: e.target.value })}
            required
          >
            <option value="">— vyber sérii —</option>
            {seriesList.map((s) => (
              <option key={s.id} value={s.id}>{s.name}</option>
            ))}
          </select>
        </div>
        <div>
          <label>Název příběhu</label>
          <input value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} required />
        </div>
        <div>
          <label>Hlavní žánr *</label>
          <input
            placeholder="např. anime isekai, dark fantasy, hard sci-fi"
            value={form.main}
            onChange={(e) => setForm({ ...form, main: e.target.value })}
            required
          />
        </div>
        <div>
          <label>Sekundární žánry (čárkou)</label>
          <input value={form.secondary} onChange={(e) => setForm({ ...form, secondary: e.target.value })} />
        </div>
        <div>
          <label>Tón *</label>
          <input
            placeholder="dark, light, melancholický, epický…"
            value={form.tone}
            onChange={(e) => setForm({ ...form, tone: e.target.value })}
            required
          />
        </div>
        <div>
          <label>Tempo</label>
          <select value={form.tempo} onChange={(e) => setForm({ ...form, tempo: e.target.value })}>
            <option value="slow">slow</option>
            <option value="medium">medium</option>
            <option value="fast">fast</option>
          </select>
        </div>
        <div>
          <label>Styl vyprávění</label>
          <select value={form.style} onChange={(e) => setForm({ ...form, style: e.target.value })}>
            <option value="third_person">er-forma</option>
            <option value="first_person">ich-forma</option>
            <option value="script">scénář</option>
          </select>
        </div>
        <div>
          <label>Poznámky pro AI</label>
          <textarea value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} />
        </div>
        <button className="btn" type="submit" disabled={loading}>
          {loading ? "Vytvářím…" : "Vytvořit příběh"}
        </button>
      </form>
    </div>
  );
}

export default function NewStoryPage() {
  return (
    <Suspense fallback={<p className="muted">Načítám…</p>}>
      <NewStoryForm />
    </Suspense>
  );
}
