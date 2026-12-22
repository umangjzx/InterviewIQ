import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowRight, Star, Users, Trophy, Zap, MessageCircle, Brain, Target, Shield, BarChart3, CheckCircle } from 'lucide-react';
import Header from '../components/ui/header';
import Footer from '../components/ui/footer';
import { getAuthToken } from '../utils/handleToken';
import { toast } from 'react-toastify';

const homeStyles = `
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&display=swap');

  .home-root { font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; }

  @keyframes float {
    0%, 100% { transform: translateY(0px) rotate(0deg); }
    50% { transform: translateY(-10px) rotate(2deg); }
  }
  @keyframes float-delayed {
    0%, 100% { transform: translateY(0px) rotate(0deg); }
    50% { transform: translateY(-15px) rotate(-2deg); }
  }
  @keyframes slow-float {
    0%, 100% { transform: translateY(0px) translateX(0px); }
    33% { transform: translateY(-20px) translateX(10px); }
    66% { transform: translateY(-10px) translateX(-10px); }
  }
  @keyframes slow-float-delayed {
    0%, 100% { transform: translateY(0px) translateX(0px); }
    33% { transform: translateY(15px) translateX(-15px); }
    66% { transform: translateY(-25px) translateX(5px); }
  }
  @keyframes slow-pulse {
    0%, 100% { opacity: 0.3; transform: scale(1); }
    50% { opacity: 0.6; transform: scale(1.1); }
  }
  @keyframes gradient-shift {
    0%, 100% { background-position: 0% 50%; }
    50% { background-position: 100% 50%; }
  }
  @keyframes shimmer {
    0% { transform: translateX(-100%); }
    100% { transform: translateX(100%); }
  }
  @keyframes fade-up {
    from { opacity: 0; transform: translateY(30px); }
    to { opacity: 1; transform: translateY(0); }
  }

  .animate-float { animation: float 3s ease-in-out infinite; }
  .animate-float-delayed { animation: float-delayed 3s ease-in-out infinite; animation-delay: 1s; }
  .animate-slow-float { animation: slow-float 8s ease-in-out infinite; }
  .animate-slow-float-delayed { animation: slow-float-delayed 10s ease-in-out infinite; }
  .animate-slow-pulse { animation: slow-pulse 4s ease-in-out infinite; }
  .animate-gradient { background-size: 200% 200%; animation: gradient-shift 4s ease infinite; }
  .animate-fade-up { animation: fade-up 0.8s ease forwards; }
  .animate-fade-up-delay-1 { animation: fade-up 0.8s 0.2s ease forwards; opacity: 0; }
  .animate-fade-up-delay-2 { animation: fade-up 0.8s 0.4s ease forwards; opacity: 0; }
  .animate-fade-up-delay-3 { animation: fade-up 0.8s 0.6s ease forwards; opacity: 0; }

  .btn-primary {
    position: relative;
    overflow: hidden;
    background: linear-gradient(135deg, #7c3aed, #3b82f6);
    transition: all 0.3s ease;
    transform: translateY(0);
  }
  .btn-primary:hover {
    transform: translateY(-2px);
    box-shadow: 0 20px 40px rgba(124, 58, 237, 0.4);
  }
  .btn-primary::before {
    content: '';
    position: absolute;
    top: 0; left: -100%;
    width: 100%; height: 100%;
    background: linear-gradient(90deg, transparent, rgba(255,255,255,0.15), transparent);
    transition: left 0.5s ease;
  }
  .btn-primary:hover::before { left: 100%; }

  .btn-secondary {
    transition: all 0.3s ease;
    transform: translateY(0);
  }
  .btn-secondary:hover {
    transform: translateY(-2px);
    background: rgba(255,255,255,0.1);
  }

  .feature-card {
    transition: all 0.4s ease;
    transform: translateY(0);
  }
  .feature-card:hover {
    transform: translateY(-8px);
    border-color: rgba(124, 58, 237, 0.5);
    box-shadow: 0 20px 40px rgba(0,0,0,0.3), 0 0 0 1px rgba(124, 58, 237, 0.2);
  }

  .stat-card {
    transition: all 0.3s ease;
  }
  .stat-card:hover {
    background: rgba(124, 58, 237, 0.2);
    border-color: rgba(124, 58, 237, 0.5);
    transform: scale(1.05);
  }
`;

const features = [
  {
    icon: Brain,
    title: 'AI-Driven Interviews',
    desc: 'Powered by advanced LLMs that adapt questions dynamically based on your answers in real time.',
    color: 'from-purple-500 to-violet-600',
    glow: 'rgba(139, 92, 246, 0.3)',
  },
  {
    icon: Shield,
    title: 'Real-time Proctoring',
    desc: 'Computer vision monitoring detects malpractice instantly, ensuring a fair assessment for everyone.',
    color: 'from-blue-500 to-cyan-600',
    glow: 'rgba(59, 130, 246, 0.3)',
  },
  {
    icon: BarChart3,
    title: 'Deep Analytics',
    desc: 'Get comprehensive feedback on every answer, a ranked leaderboard, and detailed candidate reports.',
    color: 'from-emerald-500 to-teal-600',
    glow: 'rgba(16, 185, 129, 0.3)',
  },
  {
    icon: Zap,
    title: 'Adaptive Follow-ups',
    desc: 'When answers need elaboration, the AI generates intelligent follow-up questions automatically.',
    color: 'from-orange-500 to-amber-600',
    glow: 'rgba(249, 115, 22, 0.3)',
  },
  {
    icon: CheckCircle,
    title: 'Smart Resume Matching',
    desc: 'AI parses and scores resumes against job descriptions to shortlist the best candidates instantly.',
    color: 'from-pink-500 to-rose-600',
    glow: 'rgba(236, 72, 153, 0.3)',
  },
  {
    icon: Trophy,
    title: 'Leaderboard & Rankings',
    desc: 'Ranked candidate results let recruiters instantly identify top performers at a glance.',
    color: 'from-yellow-500 to-orange-600',
    glow: 'rgba(234, 179, 8, 0.3)',
  },
];

const Home = () => {
  const [currentStat, setCurrentStat] = useState(0);
  const navigate = useNavigate();

  useEffect(() => {
    const token = getAuthToken();
    const API_URL = import.meta.env.VITE_API_URL;
    if (token) {
      fetch(`${API_URL}/users/get-id/`, {
        headers: { Authorization: `Token ${token}` },
      })
        .then(res => res.json())
        .then(data => {
          if (data.profile_id) navigate(`/profile/${data.profile_id}`);
        })
        .catch(() => {
          localStorage.removeItem('authToken');
        });
    }
    const interval = setInterval(() => setCurrentStat(prev => (prev + 1) % 3), 2000);
    return () => clearInterval(interval);
  }, [navigate]);

  const stats = [
    { number: '95%', label: 'Success Rate', icon: Trophy },
    { number: '50K+', label: 'Users Trained', icon: Users },
    { number: '1M+', label: 'Interviews Practiced', icon: Target },
  ];

  return (
    <div className="home-root min-h-screen bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900">
      <style>{homeStyles}</style>
      <Header />

      {/* ─── Hero Section ─── */}
      <section className="relative px-6 md:px-16 py-24 min-h-screen flex items-center overflow-hidden">
        <div className="max-w-7xl mx-auto w-full relative z-10 grid grid-cols-1 lg:grid-cols-2 gap-12 items-center">

          {/* Left — Text */}
          <div>
            {/* Stats Pills */}
            <div className="flex flex-wrap items-center gap-3 mb-8 animate-fade-up">
              {stats.map((stat, i) => {
                const Icon = stat.icon;
                return (
                  <div
                    key={i}
                    className={`flex items-center space-x-2 px-4 py-2 bg-white/10 backdrop-blur-sm rounded-full border border-white/20 stat-card cursor-default ${currentStat === i ? 'bg-purple-500/20 border-purple-400/50 scale-105' : ''}`}
                  >
                    <Icon className="w-4 h-4 text-purple-300" />
                    <span className="text-white font-bold text-sm">{stat.number}</span>
                    <span className="text-gray-300 text-xs">{stat.label}</span>
                  </div>
                );
              })}
            </div>

            <h1 className="animate-fade-up-delay-1 text-6xl md:text-8xl font-black leading-tight mb-6">
              <span className="text-transparent bg-gradient-to-r from-white via-purple-200 to-blue-200 bg-clip-text">
                Master Any
              </span>
              <br />
              <span
                className="text-transparent animate-gradient bg-clip-text"
                style={{ backgroundImage: 'linear-gradient(135deg, #a855f7, #ec4899, #3b82f6, #a855f7)' }}
              >
                Interview
              </span>
            </h1>

            <p className="animate-fade-up-delay-2 text-lg md:text-xl text-gray-300 mb-10 leading-relaxed max-w-xl">
              Transform your recruitment with AI-powered interviews — adaptive questioning,
              real-time proctoring, instant scoring, and ranked candidate analytics.
            </p>

            <div className="animate-fade-up-delay-3 flex flex-wrap gap-4">
              <button
                onClick={() => navigate('/signup')}
                className="btn-primary text-white px-8 py-4 rounded-xl font-semibold text-lg flex items-center gap-2"
              >
                Get Started Free
                <ArrowRight className="w-5 h-5" />
              </button>
              <button
                onClick={() => navigate('/login')}
                className="btn-secondary text-white px-8 py-4 rounded-xl font-semibold text-lg border border-white/20 backdrop-blur-sm flex items-center gap-2"
              >
                Sign In
              </button>
            </div>

            <div className="animate-fade-up-delay-3 flex items-center gap-2 mt-8">
              {[...Array(5)].map((_, i) => (
                <Star key={i} className="w-4 h-4 text-yellow-400 fill-current" />
              ))}
              <span className="text-gray-400 text-sm ml-2">Trusted by 50,000+ professionals</span>
            </div>
          </div>

          {/* Right — Floating Chat Preview */}
          <div className="relative w-full h-96 hidden lg:block">
            <div className="absolute top-8 right-8 bg-gradient-to-r from-purple-500/90 to-blue-500/90 backdrop-blur-sm text-white p-5 rounded-2xl rounded-tr-sm shadow-2xl animate-float max-w-xs">
              <p className="text-sm font-medium">"Tell me about a time you solved a complex technical problem."</p>
              <div className="flex items-center space-x-2 mt-3">
                <div className="w-6 h-6 bg-white/20 rounded-full flex items-center justify-center">
                  <Brain className="w-3 h-3" />
                </div>
                <span className="text-xs opacity-75 font-medium">AI Interviewer</span>
                <span className="ml-auto text-xs opacity-60 bg-white/10 px-2 py-0.5 rounded-full">Live</span>
              </div>
            </div>

            <div className="absolute top-36 right-20 bg-white/95 backdrop-blur-sm text-gray-800 p-4 rounded-2xl rounded-br-sm shadow-2xl animate-float-delayed max-w-xs">
              <p className="text-sm">"I architected a distributed caching layer that reduced DB load by 60%..."</p>
              <div className="flex items-center space-x-2 mt-2">
                <div className="w-6 h-6 bg-purple-100 rounded-full flex items-center justify-center">
                  <MessageCircle className="w-3 h-3 text-purple-600" />
                </div>
                <span className="text-xs text-gray-500 font-medium">Candidate</span>
              </div>
            </div>

            <div className="absolute bottom-20 right-12 bg-gradient-to-r from-green-500/90 to-emerald-600/90 backdrop-blur-sm text-white p-4 rounded-2xl shadow-2xl animate-float">
              <div className="flex items-center space-x-2 mb-1">
                <Zap className="w-4 h-4" />
                <span className="text-sm font-semibold">AI Score: 8.7 / 10</span>
              </div>
              <p className="text-xs opacity-90">Excellent depth & structured thinking 🏆</p>
            </div>

            {/* Glow Blobs */}
            <div className="absolute top-0 right-0 w-32 h-32 bg-purple-400/20 rounded-full animate-slow-pulse" />
            <div className="absolute bottom-8 right-4 w-24 h-24 bg-blue-400/20 rounded-full animate-slow-pulse" style={{ animationDelay: '1s' }} />
          </div>
        </div>

        {/* Background Blobs */}
        <div className="absolute inset-0 overflow-hidden pointer-events-none">
          <div className="absolute -top-40 -right-40 w-96 h-96 bg-gradient-to-br from-purple-600/30 to-blue-600/30 rounded-full blur-3xl animate-slow-float" />
          <div className="absolute -bottom-32 -left-32 w-80 h-80 bg-gradient-to-tr from-blue-600/30 to-cyan-600/30 rounded-full blur-3xl animate-slow-float-delayed" />
          <div className="absolute top-1/3 left-1/4 w-64 h-64 bg-gradient-to-br from-purple-400/20 to-pink-400/20 rounded-full blur-2xl animate-slow-pulse" />
        </div>
      </section>

      {/* ─── Features Section ─── */}
      <section className="relative px-6 md:px-16 py-24">
        <div className="max-w-7xl mx-auto">
          <div className="text-center mb-16">
            <h2 className="text-4xl md:text-5xl font-black text-white mb-4">
              Everything you need for{' '}
              <span className="text-transparent bg-gradient-to-r from-purple-400 to-blue-400 bg-clip-text">
                perfect hiring
              </span>
            </h2>
            <p className="text-gray-400 text-lg max-w-2xl mx-auto">
              From AI-driven question generation to real-time proctoring and deep analytics — all in one platform.
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
            {features.map((f, i) => {
              const Icon = f.icon;
              return (
                <div
                  key={i}
                  className="feature-card bg-white/5 border border-white/10 backdrop-blur-sm rounded-2xl p-6 cursor-default"
                  style={{ animationDelay: `${i * 0.1}s` }}
                >
                  <div
                    className={`w-12 h-12 rounded-xl bg-gradient-to-br ${f.color} flex items-center justify-center mb-4 shadow-lg`}
                    style={{ boxShadow: `0 8px 24px ${f.glow}` }}
                  >
                    <Icon className="w-6 h-6 text-white" />
                  </div>
                  <h3 className="text-white font-bold text-lg mb-2">{f.title}</h3>
                  <p className="text-gray-400 text-sm leading-relaxed">{f.desc}</p>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* ─── CTA Banner ─── */}
      <section className="relative px-6 md:px-16 py-20">
        <div className="max-w-4xl mx-auto text-center">
          <div className="bg-gradient-to-r from-purple-900/60 to-blue-900/60 backdrop-blur-xl border border-purple-500/20 rounded-3xl p-12 relative overflow-hidden">
            <div className="absolute inset-0 bg-gradient-to-r from-purple-500/10 to-blue-500/10 animate-gradient rounded-3xl" />
            <div className="relative z-10">
              <h2 className="text-4xl md:text-5xl font-black text-white mb-4">
                Ready to transform your interviews?
              </h2>
              <p className="text-gray-300 text-lg mb-8 max-w-xl mx-auto">
                Join thousands of companies using InterXAI to find top talent faster and smarter.
              </p>
              <div className="flex flex-wrap justify-center gap-4">
                <button
                  onClick={() => navigate('/signup')}
                  className="btn-primary text-white px-10 py-4 rounded-xl font-bold text-lg flex items-center gap-2"
                >
                  Start for Free
                  <ArrowRight className="w-5 h-5" />
                </button>
                <button
                  onClick={() => navigate('/about')}
                  className="btn-secondary text-white px-10 py-4 rounded-xl font-semibold text-lg border border-white/20"
                >
                  Learn More
                </button>
              </div>
            </div>
          </div>
        </div>
      </section>

      <Footer />
    </div>
  );
};

export default Home;
