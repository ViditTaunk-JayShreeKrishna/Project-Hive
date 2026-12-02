import React, { useState } from 'react';
import axios from 'axios';
import { useNavigate, useSearchParams } from 'react-router-dom';
import StyledCard from './StyledCard';
import BASE_URL from '../config';

function ResetPassword() {
  const [params] = useSearchParams();
  const uid = params.get('uid');
  const token = params.get('token');
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [message, setMessage] = useState('');
  const [done, setDone] = useState(false);
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (password !== confirm) {
      setMessage('Passwords do not match.');
      return;
    }
    try {
      await axios.post(`${BASE_URL}/api/auth/password-reset/confirm/`, {
        uid,
        token,
        new_password: password,
        confirm_password: confirm,
      });
      setDone(true);
      setMessage('Password updated. Redirecting to login...');
      setTimeout(() => navigate('/login'), 1500);
    } catch (err) {
      setMessage(err.response?.data?.error || 'Failed to reset password.');
    }
  };

  if (!uid || !token) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-100 p-4">
        <StyledCard>
          <p className="text-center text-gray-700">This reset link is invalid. Request a new one from the forgot password page.</p>
        </StyledCard>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-100 p-4">
      <StyledCard>
        <h2 className="text-2xl font-bold mb-4 text-center text-indigo-600 border-b-4 border-indigo-300 pb-2">Set a New Password</h2>
        <form onSubmit={handleSubmit} className="space-y-4">
          <input type="password" placeholder="New password" value={password} onChange={(e) => setPassword(e.target.value)} required className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-400" />
          <input type="password" placeholder="Confirm password" value={confirm} onChange={(e) => setConfirm(e.target.value)} required className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-400" />
          <button type="submit" disabled={done} className="w-full bg-blue-600 hover:bg-blue-700 text-white py-2 px-4 rounded-lg font-semibold transition duration-200 disabled:opacity-50">
            Reset Password
          </button>
        </form>
        {message && <p className="mt-4 text-center text-sm text-gray-600">{message}</p>}
      </StyledCard>
    </div>
  );
}

export default ResetPassword;
