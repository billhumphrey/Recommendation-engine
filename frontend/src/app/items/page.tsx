"use client";
import { useEffect, useState } from "react";
import { api, Item } from "@/lib/api";

export default function ItemsPage() {
  const [items, setItems] = useState<Item[]>([]);
  const [search, setSearch] = useState("");

  async function load() {
    const results = await api.listItems({ search: search || undefined, limit: 30 });
    setItems(results);
  }

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function handleView(item: Item) {
    try {
      await api.sendEvent(item.id, "view");
    } catch (e) {
      // viewing without auth is fine to fail silently in this simple demo
    }
  }

  return (
    <div>
      <h1 className="text-2xl font-bold mb-4">Browse Items</h1>
      <form
        onSubmit={(e) => { e.preventDefault(); load(); }}
        className="flex gap-2 mb-6"
      >
        <input
          value={search} onChange={(e) => setSearch(e.target.value)}
          placeholder="Search items..."
          className="border border-gray-300 rounded-lg px-3 py-2 flex-1"
        />
        <button className="bg-brand text-white px-4 py-2 rounded-lg">Search</button>
      </form>
      <div className="space-y-3">
        {items.map((item) => (
          <div
            key={item.id}
            onClick={() => handleView(item)}
            className="border border-gray-200 rounded-lg p-4 bg-white hover:shadow-sm cursor-pointer"
          >
            <div className="flex justify-between">
              <h3 className="font-semibold">{item.title}</h3>
              <span className="text-xs text-gray-400">{item.category}</span>
            </div>
            <p className="text-sm text-gray-600 mt-1">{item.description}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
