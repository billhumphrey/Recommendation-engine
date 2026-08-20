import Link from "next/link";

export default function Home() {
  return (
    <div className="text-center py-20">
      <h1 className="text-4xl font-bold mb-4">Real-Time Recommendation Engine</h1>
      <p className="text-gray-600 mb-8">
        Personalized recommendations powered by hybrid collaborative + content-based filtering.
      </p>
      <div className="flex justify-center gap-4">
        <Link href="/register" className="bg-brand text-white px-6 py-3 rounded-lg hover:bg-brand-dark">
          Get Started
        </Link>
        <Link href="/login" className="border border-gray-300 px-6 py-3 rounded-lg hover:bg-gray-100">
          Log In
        </Link>
      </div>
    </div>
  );
}
