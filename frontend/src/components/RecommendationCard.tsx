"use client";
import { Recommendation, api } from "@/lib/api";

export default function RecommendationCard({ rec, onActed }: { rec: Recommendation; onActed?: () => void }) {
  const { item, reason } = rec;

  async function act(event_type: "view" | "like" | "save") {
    try {
      await api.sendEvent(item.id, event_type);
      onActed?.();
    } catch (e) {
      console.error(e);
    }
  }

  return (
    <div className="border border-gray-200 rounded-xl p-4 bg-white shadow-sm hover:shadow-md transition-shadow">
      <div className="h-32 rounded-lg bg-gradient-to-br from-brand/20 to-brand/5 mb-3 flex items-center justify-center text-brand font-semibold">
        {item.category}
      </div>
      <h3 className="font-semibold mb-1">{item.title}</h3>
      <p className="text-sm text-gray-600 mb-2 line-clamp-2">{item.description}</p>
      <p className="text-xs text-gray-400 italic mb-3">{reason}</p>
      <div className="flex gap-2">
        <button onClick={() => act("view")} className="text-xs px-3 py-1 rounded border border-gray-300 hover:bg-gray-100">
          View
        </button>
        <button onClick={() => act("like")} className="text-xs px-3 py-1 rounded border border-gray-300 hover:bg-gray-100">
          Like
        </button>
        <button onClick={() => act("save")} className="text-xs px-3 py-1 rounded border border-gray-300 hover:bg-gray-100">
          Save
        </button>
      </div>
    </div>
  );
}
