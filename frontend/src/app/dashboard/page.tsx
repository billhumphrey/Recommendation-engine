"use client";
import { useEffect, useState } from "react";
import { api, RecommendationResponse } from "@/lib/api";
import RecommendationCard from "@/components/RecommendationCard";

export default function DashboardPage() {
  const [data, setData] = useState<RecommendationResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    try {
      const resp = await api.getRecommendations(6);
      setData(resp);
    } catch (err: any) {
      setError(err.message);
    }
  }

  useEffect(() => {
    load();
  }, []);

  return (
    <div>
      <h1 className="text-2xl font-bold mb-1">Recommended for You</h1>
      {data && (
        <p className="text-sm text-gray-400 mb-6">
          {data.generated_from_cache ? "Served from cache" : "Freshly generated"} · algorithm: {data.algorithm_variant}
        </p>
      )}
      {error && <p className="text-red-500">{error}</p>}
      <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-4">
        {data?.recommendations.map((rec) => (
          <RecommendationCard key={rec.item.id} rec={rec} onActed={load} />
        ))}
      </div>
      {data && data.recommendations.length === 0 && (
        <p className="text-gray-500">No recommendations yet - browse some items to get started.</p>
      )}
    </div>
  );
}
