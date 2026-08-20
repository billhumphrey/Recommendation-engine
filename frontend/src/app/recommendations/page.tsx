"use client";
import { useEffect, useState } from "react";
import { api, RecommendationResponse } from "@/lib/api";
import RecommendationCard from "@/components/RecommendationCard";

const CATEGORIES = [
  "Software Engineering", "Data Science", "Machine Learning", "Cloud & DevOps",
  "Web Development", "Mobile Development", "Cybersecurity", "Product Management",
  "UX/UI Design", "Business & Finance",
];

export default function RecommendationsPage() {
  const [category, setCategory] = useState<string>("");
  const [data, setData] = useState<RecommendationResponse | null>(null);

  async function load() {
    const resp = await api.getRecommendations(12, category || undefined);
    setData(resp);
  }

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [category]);

  return (
    <div>
      <h1 className="text-2xl font-bold mb-4">All Recommendations</h1>
      <select
        value={category}
        onChange={(e) => setCategory(e.target.value)}
        className="border border-gray-300 rounded-lg px-3 py-2 mb-6"
      >
        <option value="">All categories</option>
        {CATEGORIES.map((c) => (
          <option key={c} value={c}>{c}</option>
        ))}
      </select>
      <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-4">
        {data?.recommendations.map((rec) => (
          <RecommendationCard key={rec.item.id} rec={rec} onActed={load} />
        ))}
      </div>
    </div>
  );
}
