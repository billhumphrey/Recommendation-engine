"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";

export default function ProfilePage() {
  const [user, setUser] = useState<any>(null);
  const [analytics, setAnalytics] = useState<any>(null);

  useEffect(() => {
    api.me().then(setUser).catch(() => {});
    api.analyticsSummary().then(setAnalytics).catch(() => {});
  }, []);

  return (
    <div>
      <h1 className="text-2xl font-bold mb-4">Profile</h1>
      {user && (
        <div className="bg-white border border-gray-200 rounded-lg p-4 mb-6">
          <p><span className="text-gray-400">Email:</span> {user.email}</p>
          <p><span className="text-gray-400">Name:</span> {user.full_name || "—"}</p>
          <p><span className="text-gray-400">Joined:</span> {new Date(user.created_at).toLocaleDateString()}</p>
        </div>
      )}
      {analytics && (
        <div>
          <h2 className="font-semibold mb-2">Platform Analytics</h2>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-sm">
            {Object.entries(analytics).map(([k, v]) => (
              <div key={k} className="bg-white border border-gray-200 rounded-lg p-3">
                <div className="text-gray-400">{k}</div>
                <div className="font-semibold">{String(v)}</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
