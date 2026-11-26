"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";

export default function StoriesPage() {
  const [stories, setStories] = useState<any[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    api.listStories()
      .then(setStories)
      .catch((e) => setError(e.message));
  }, []);

  return (
    <div>
      <h1>Příběhy</h1>
      <p className="muted">Všechny příběhy napříč sériemi.</p>
      {error && <p className="error">{error}</p>}
      <div className="row" style={{ marginBottom: "1.25rem" }}>
        <a className="btn" href="/stories/new">Nový příběh</a>
      </div>
      {stories.length === 0 ? (
        <div className="empty">Žádné příběhy.</div>
      ) : (
        <div className="grid grid-2">
          {stories.map((st) => (
            <a key={st.id} href={`/stories/${st.id}`} className="card">
              <h3>{st.title}</h3>
              <p className="meta">
                <span className="badge">{st.status}</span>{" "}
                engagement {(st.engagement_score ?? 0).toFixed(2)}
              </p>
              <p className="meta">{st.genre?.main} · {st.genre?.tone}</p>
            </a>
          ))}
        </div>
      )}
    </div>
  );
}
