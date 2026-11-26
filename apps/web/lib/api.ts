const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options?.headers || {}),
    },
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || res.statusText);
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

export const api = {
  listSeries: () => request<any[]>("/series"),
  createSeries: (data: { name: string; description?: string }) =>
    request<any>("/series", { method: "POST", body: JSON.stringify(data) }),
  getSeries: (id: string) => request<any>(`/series/${id}`),
  listCharacters: (seriesId: string) => request<any[]>(`/series/${seriesId}/characters`),
  createCharacter: (seriesId: string, data: any) =>
    request<any>(`/series/${seriesId}/characters`, { method: "POST", body: JSON.stringify(data) }),

  listStories: (seriesId?: string) =>
    request<any[]>(seriesId ? `/stories?series_id=${seriesId}` : "/stories"),
  createStory: (data: any) =>
    request<any>("/stories", { method: "POST", body: JSON.stringify(data) }),
  getStory: (id: string) => request<any>(`/stories/${id}`),
  getStoryCharacters: (id: string) => request<any[]>(`/stories/${id}/characters`),

  listChapters: (storyId: string) => request<any[]>(`/stories/${storyId}/chapters`),
  generateChapter: (storyId: string, instruction?: string) =>
    request<any>(`/stories/${storyId}/chapters/generate`, {
      method: "POST",
      body: JSON.stringify({ instruction, use_inspiration: true }),
    }),
  getChapter: (storyId: string, chapterId: string) =>
    request<any>(`/stories/${storyId}/chapters/${chapterId}`),

  addFeedback: (chapterId: string, type: string, content?: string) =>
    request<any>(`/chapters/${chapterId}/feedback`, {
      method: "POST",
      body: JSON.stringify({ type, content }),
    }),
  feedbackSummary: (chapterId: string) =>
    request<any>(`/chapters/${chapterId}/feedback/summary`),

  triggerAgent: (storyId: string, force_action?: string) =>
    request<any>(`/agent/trigger/${storyId}`, {
      method: "POST",
      body: JSON.stringify(force_action ? { force_action } : {}),
    }),
  recommendAction: (storyId: string) => request<any>(`/agent/recommend/${storyId}`),
  agentRuns: (storyId: string) => request<any[]>(`/agent/runs/${storyId}`),
};
