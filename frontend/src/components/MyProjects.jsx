import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import axios from 'axios';
import BASE_URL from '../config';

function MyProjects() {
  const [projects, setProjects] = useState([]);
  const [page, setPage] = useState(1);
  const [hasNext, setHasNext] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const token = localStorage.getItem('accessToken');
    setLoading(true);
    axios
      .get(`${BASE_URL}/api/projects/`, {
        params: { page },
        headers: { Authorization: `Bearer ${token}` },
      })
      .then((res) => {
        setProjects(res.data.results);
        setHasNext(Boolean(res.data.next));
        setError('');
      })
      .catch(() => setError('Failed to load your projects.'))
      .finally(() => setLoading(false));
  }, [page]);

  return (
    <div className="min-h-screen bg-gray-50 p-8 flex flex-col items-center">
      <h2 className="text-3xl font-bold text-center text-indigo-700 mb-8 border-b-4 border-indigo-300 pb-2">My Projects</h2>
      {loading && <p className="text-gray-600">Loading...</p>}
      {error && <p className="text-red-600">{error}</p>}
      {!loading && !error && projects.length === 0 && (
        <p className="text-gray-600 text-lg">No saved projects yet. Generate one from your suggestions.</p>
      )}
      <ul className="space-y-4 w-full max-w-3xl">
        {projects.map((p) => (
          <li key={p.id} className="flex justify-between items-center bg-white p-4 rounded-xl shadow">
            <div>
              <div className="text-gray-800 font-semibold">{p.title}</div>
              <div className="text-sm text-gray-500">{new Date(p.created_at).toLocaleString()}</div>
            </div>
            <Link to={`/project/${p.id}`} className="px-4 py-2 rounded-lg text-white font-semibold bg-indigo-600 hover:bg-indigo-700">
              View
            </Link>
          </li>
        ))}
      </ul>
      <div className="mt-6 space-x-4">
        <button disabled={page === 1} onClick={() => setPage(page - 1)} className="px-3 py-1 border rounded disabled:opacity-40">Previous</button>
        <button disabled={!hasNext} onClick={() => setPage(page + 1)} className="px-3 py-1 border rounded disabled:opacity-40">Next</button>
      </div>
    </div>
  );
}

export default MyProjects;
