"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { api } from "@/lib/api";

export default function StoryDetailPage() {
  const params = useParams();
  const storyId = params.id as string;

  const [story, setStory] = useState<any>(null);
  const [chapters, setChapters] = useState<any[]>([]);
  const [selected, setSelected] = useState<any>(null);
  const [summary, setSummary] = useState<any>(null);
  const [recommend, setRecommend] = useState<any>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");

  const load = async () => {
    try {
      const [st, ch] = await Promise.all([
        api.getStory(storyId),
        api.listChapters(storyId),
      ]);
      setStory(st);
      setChapters(ch);
      if (ch.length && !selected) setSelected(ch[ch.length - 1]);
    } catch (e: any) {
      setError(e.message);
    }
  };

  useEffect(() => { load(); }, [storyId]);

  useEffect(() => {
    if (selected?.id) {
      api.feedbackSummary(selected.id).then(setSummary).catch(() => setSummary(null));
    }
  }, [selected?.id]);

  useEffect(() => {
    api.recommendAction(storyId).then(setRecommend).catch(() => setRecommend(null));
  }, [storyId, chapters.length]);

  const generate = async () => {
    setBusy(true);
    setMsg("");
    setError("");
    try {
      const ch = await api.generateChapter(storyId);
      setMsg(`Vygenerována kapitola ${ch.chapter_number}: ${ch.title}`);
      await load();
      setSelected(ch);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  };

  const feedback = async (type: string) => {
    if (!selected) return;
    setBusy(true);
    try {
      await api.addFeedback(selected.id, type);
      const s = await api.feedbackSummary(selected.id);
      setSummary(s);
      setMsg(`Feedback (${type}) odeslán`);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  };

  const runAgent = async () => {
    setBusy(true);
    setMsg("");
    setError("");
    try {
      const res = await api.triggerAgent(storyId);
      setMsg(`Agent: ${res.action} — ${res.reasoning}`);
      await load();
      if (res.result?.new_chapter_id) {
        const list = await api.listChapters(storyId);
        const found = list.find((c: any) => c.id === res.result.new_chapter_id);
        if (found) setSelected(found);
      }
    } catch (e: any) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  };

  if (!story && !error) return <p className="muted">Načítám…</p>;

  return (
    <div>
      <p className="meta"><a href="/stories">← Příběhy</a></p>
      <h1>{story?.title}</h1>
      <p className="muted">
        <span className="badge">{story?.status}</span>{" "}
        {story?.genre?.main} · {story?.genre?.tone} · engagement{" "}
        {(story?.engagement_score ?? 0).toFixed(2)}
      </p>
      {error && <p className="error">{error}</p>}
      {msg && <p className="success">{msg}</p>}

      <div className="row" style={{ margin: "1.25rem 0" }}>
        <button className="btn" onClick={generate} disabled={busy}>
          {busy ? "Pracuji…" : "Generovat kapitolu"}
        </button>
        <button className="btn btn-ghost" onClick={runAgent} disabled={busy}>
          Spustit Agent Continuator
        </button>
      </div>

      {recommend && (
        <div className="card">
          <strong>Doporučení agenta:</strong>{" "}
          <span className="badge badge-ok">{recommend.recommended_action}</span>
          <p className="meta" style={{ marginTop: 6 }}>{recommend.reasoning}</p>
        </div>
      )}

      <div style={{ display: "grid", gridTemplateColumns: "220px 1fr", gap: "1.25rem" }}>
        <div>
          <h2>Kapitoly</h2>
          {chapters.length === 0 ? (
            <p className="muted">Zatím žádné.</p>
          ) : (
            chapters.map((c) => (
              <button
                key={c.id}
                className="btn btn-ghost btn-sm"
                style={{
                  display: "block",
                  width: "100%",
                  marginBottom: 6,
                  textAlign: "left",
                  borderColor: selected?.id === c.id ? "var(--accent)" : undefined,
                }}
                onClick={() => setSelected(c)}
              >
                {c.chapter_number}. {c.title || "Bez názvu"}
              </button>
            ))
          )}
        </div>

        <div>
          {selected ? (
            <div className="card">
              <h3>
                Kapitola {selected.chapter_number}: {selected.title}
              </h3>
              <p className="meta">
                {selected.generated_by} · {selected.status}
              </p>
              {selected.summary && (
                <p className="meta" style={{ marginTop: 8 }}>{selected.summary}</p>
              )}
              <div className="chapter-content">{selected.content}</div>

              <div className="row" style={{ marginTop: "1rem" }}>
                <button className="btn btn-sm" onClick={() => feedback("like")} disabled={busy}>👍 Like</button>
                <button className="btn btn-sm btn-ghost" onClick={() => feedback("dislike")} disabled={busy}>👎 Dislike</button>
              </div>

              {summary && (
                <p className="meta" style={{ marginTop: 12 }}>
                  Feedback: {summary.likes} like / {summary.dislikes} dislike ·{" "}
                  engagement {summary.engagement_score}
                </p>
              )}
            </div>
          ) : (
            <div className="empty">Vyber kapitolu nebo vygeneruj první.</div>
          )}
        </div>
      </div>
    </div>
  );
}
