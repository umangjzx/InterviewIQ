import React, { useState } from 'react';
import { Eye, EyeOff, Loader2, User, Lock } from 'lucide-react';

const LoginForm = ({ onLogin, onForgotPassword, isLoading }) => {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);

  const handleSubmit = (e) => {
    e.preventDefault();
    onLogin(username, password);
  };

  return (
    <div className="space-y-6">
      <div className="text-center mb-10">
        <div className="inline-flex items-center justify-center w-20 h-20 bg-gradient-to-br from-purple-500/20 to-blue-600/20 rounded-2xl mb-6 shadow-[0_0_30px_rgba(124,58,237,0.3)] transform hover:scale-105 transition-all duration-300 border border-purple-500/30">
          <User className="w-10 h-10 text-purple-400" />
        </div>
        <h2 className="text-4xl font-black mb-2 animate-fade-up">
          <span className="text-transparent bg-gradient-to-r from-white via-purple-200 to-blue-200 bg-clip-text">
            Welcome Back
          </span>
        </h2>
        <p className="text-slate-400 mt-2 font-medium animate-fade-up" style={{ animationDelay: '100ms' }}>Sign in to your account</p>
      </div>

      <form onSubmit={handleSubmit} className="space-y-5 animate-fade-up" style={{ animationDelay: '200ms' }}>
        <div className="relative group">
          <User className="absolute left-4 top-1/2 transform -translate-y-1/2 text-slate-400 w-5 h-5 group-focus-within:text-purple-400 transition-colors z-10" />
          <input
            type="text"
            placeholder="Username"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            className="w-full pl-12 pr-4 py-4 rounded-xl bg-slate-800/50 border border-slate-700 focus:border-purple-500 focus:ring-4 focus:ring-purple-500/10 transition-all duration-300 placeholder-slate-500 text-white shadow-inner font-medium"
            required
          />
        </div>

        <div className="relative group">
          <Lock className="absolute left-4 top-1/2 transform -translate-y-1/2 text-slate-400 w-5 h-5 group-focus-within:text-purple-400 transition-colors z-10" />
          <input
            type={showPassword ? "text" : "password"}
            placeholder="Password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="w-full pl-12 pr-12 py-4 rounded-xl bg-slate-800/50 border border-slate-700 focus:border-purple-500 focus:ring-4 focus:ring-purple-500/10 transition-all duration-300 placeholder-slate-500 text-white shadow-inner font-medium"
            required
          />
          <button
            type="button"
            onClick={() => setShowPassword(!showPassword)}
            className="absolute right-4 top-1/2 transform -translate-y-1/2 text-slate-400 hover:text-purple-400 transition-colors p-1"
          >
            {showPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
          </button>
        </div>

        <button
          type="submit"
          disabled={isLoading}
          className="w-full py-4 bg-gradient-to-r from-purple-600 to-blue-600 rounded-xl hover:from-purple-700 hover:to-blue-700 transform hover:-translate-y-1 transition-all duration-300 disabled:opacity-70 disabled:cursor-not-allowed disabled:transform-none font-bold text-white shadow-[0_10px_20px_rgba(124,58,237,0.3)] hover:shadow-[0_15px_30px_rgba(124,58,237,0.4)] text-lg border border-white/10"
        >
          {isLoading ? (
            <div className="flex items-center justify-center space-x-3">
              <Loader2 className="w-6 h-6 animate-spin text-white/80" />
              <span>Authenticating...</span>
            </div>
          ) : (
            'Sign In'
          )}
        </button>

        <div className="text-center">
          <button
            type="button"
            onClick={onForgotPassword}
            className="text-sm text-purple-400 hover:text-purple-300 transition-colors duration-300 hover:underline"
          >
            Forgot your password?
          </button>
        </div>
      </form>
    </div>
  );
};

export default LoginForm;