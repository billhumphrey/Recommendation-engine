"use client";
import { useEffect, useState } from "react";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

type ExperimentResult = {
  experiment_id: string;
  variant: string;
  users: number;
  impressions: number;
  clicks: number;
  conversions: number;
  ctr: number;
  conversion_rate: number;
};

export default function ExperimentsPage() {
  const [experimentId, setExperimentId] = useState("");
  const [results, setResults] = useState<ExperimentResult[]>([]);
  const [error, setError] = useState<string | null>(null);

  async function loadResults() {
    if (!experimentId) return;
    setError(null);
    try {
      const res = await fetch(`${API_URL}/api/v1/experiments/${experimentId}/results`);
      if (!res.ok) throw new Error("Could not load results for that experiment id");
      setResults(await res.json());
    } catch (e: any) {
      setError(e.message);
      setResults([]);
    }
  }

  useEffect(() => {
    if (experimentId) loadResults();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [experimentId]);

  return (
    <div>
      <h1 className="text-2xl font-bold mb-2">A/B Test Results</h1>
      <p className="text-sm text-gray-500 mb-6">
        Compares real impression/click/conversion counters between variants. Create an experiment via
        <code className="mx-1 px-1 bg-gray-100 rounded">POST /api/v1/experiments</code> to get an id.
      </p>
      <input
        value={experimentId}
        onChange={(e) => setExperimentId(e.target.value)}
        placeholder="Experiment ID"
        className="border border-gray-300 rounded-lg px-3 py-2 mb-6 w-full max-w-md"
      />
      {error && <p className="text-red-500 text-sm mb-4">{error}</p>}
      {results.length > 0 && (
        <table className="w-full text-sm bg-white border border-gray-200 rounded-lg overflow-hidden">
          <thead className="bg-gray-100 text-left">
            <tr>
              <th className="p-3">Variant</th>
              <th className="p-3">Users</th>
              <th className="p-3">Impressions</th>
              <th className="p-3">Clicks</th>
              <th className="p-3">CTR</th>
              <th className="p-3">Conversions</th>
              <th className="p-3">Conv. Rate</th>
            </tr>
          </thead>
          <tbody>
            {results.map((r) => (
              <tr key={r.variant} className="border-t border-gray-100">
                <td className="p-3 font-semibold">{r.variant}</td>
                <td className="p-3">{r.users}</td>
                <td className="p-3">{r.impressions}</td>
                <td className="p-3">{r.clicks}</td>
                <td className="p-3">{(r.ctr * 100).toFixed(1)}%</td>
                <td className="p-3">{r.conversions}</td>
                <td className="p-3">{(r.conversion_rate * 100).toFixed(1)}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
