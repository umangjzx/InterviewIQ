import React, { useEffect, useState } from 'react';
import { useNavigate, useLocation, Link, NavLink } from 'react-router-dom';

const Header = ({ viewerType: propViewerType }) => {
  const navigate = useNavigate();
  const location = useLocation();

  const [viewerType, setViewerType] = useState('guest');
  const [orgId, setOrgId] = useState(null);
  const [hasProfile, setHasProfile] = useState(false);

  const token = localStorage.getItem('authToken');

  const isOrgDashboardPage = location.pathname.startsWith('/org-dashboard');
  const isOrgRegisterPage = location.pathname === '/register-org';
  const isDefaultPage = ['/', '/login', '/signup', '/about'].includes(location.pathname);
const baseUrl=import.meta.env.VITE_API_URL;
  useEffect(() => {
    if (!token) {
      setViewerType('guest');
    } else if (propViewerType === 'owner') {
      setViewerType('owner');
    } else {
      setViewerType('authenticated');
    }

    if (token) {
      // Check profile
      fetch(`${baseUrl}/users/get-id/`, {
        headers: { Authorization: `Token ${token}` },
      })
        .then(res => res.json())
        .then(data => {
          if (data.success) setHasProfile(true);
        })
        .catch(() => setHasProfile(false));

      // Check organization
      fetch(`${baseUrl}/organization/get-org-id/`, {
        headers: { Authorization: `Token ${token}` },
      })
        .then(res => res.json())
        .then(data => {
          if (data.organization_id) {
            setOrgId(data.organization_id);
          } else {
            setOrgId(null); // gracefully handle non-org users
          }
        })
        .catch(() => setOrgId(null));
    }
  }, [location.pathname, propViewerType, token]);

  const handleLogout = () => {
    localStorage.removeItem('authToken');
    setViewerType('guest');
    navigate('/login');
  };

  const handleBackToProfile = async () => {
    try {
      const res = await fetch(`${baseUrl}/users/get-id/`, {
        headers: { Authorization: `Token ${token}` },
      });
      const data = await res.json();
      if (data.success) {
        navigate(`/profile/${data.profile_id}`);
      }
    } catch (err) {
      console.error("Error navigating to profile:", err);
    }
  };

  return (
    <nav className="flex items-center justify-between px-16 py-8 bg-black/20 backdrop-blur-xl border-b border-white/10 sticky top-0 z-50">
      <div className="flex items-center space-x-4">
        <div className="flex relative">
          <div className="w-10 h-10 bg-gradient-to-r from-purple-400 to-blue-400 rounded-full animate-pulse"></div>
          <div className="w-10 h-10 bg-gradient-to-r from-blue-400 to-cyan-400 rounded-full -ml-4 animate-pulse delay-150"></div>
        </div>
        <span className="text-3xl font-bold bg-gradient-to-r from-white to-gray-300 bg-clip-text text-transparent">
          InterXAI
        </span>
      </div>

      <div className="flex items-center space-x-12">
        <NavLink to="/" className={({isActive}) => `text-lg font-medium relative group ${isActive ? 'text-white' : 'text-gray-300'} hover:text-purple-300`}>
          Home
          <span className="absolute -bottom-1 left-0 w-0 h-0.5 bg-purple-400 group-hover:w-full transition-all duration-300"></span>
        </NavLink>

        <NavLink to="/about" className={({isActive}) => `text-lg font-medium relative group ${isActive ? 'text-white' : 'text-gray-300'} hover:text-white`}>
          About
          <span className="absolute -bottom-1 left-0 w-0 h-0.5 bg-purple-400 group-hover:w-full transition-all duration-300"></span>
        </NavLink>

        {/* -------- OWNER -------- */}
        {viewerType === 'owner' && (
          <>
            {isOrgDashboardPage ? (
              <>
                <button
                  onClick={handleBackToProfile}
                  className="text-gray-300 hover:text-white text-lg font-medium relative group"
                >
                  Back to Profile
                  <span className="absolute -bottom-1 left-0 w-0 h-0.5 bg-purple-400 group-hover:w-full transition-all duration-300"></span>
                </button>
                <Link
                  to="/interview"
                  className="text-gray-300 hover:text-white text-lg font-medium relative group"
                >
                  Set Interview
                  <span className="absolute -bottom-1 left-0 w-0 h-0.5 bg-purple-400 group-hover:w-full transition-all duration-300"></span>
                </Link>
              </>
            ) : orgId ? (
              <Link
                to={`/org-dashboard/${orgId}`}
                className="text-gray-300 hover:text-white text-lg font-medium relative group"
              >
                Go to Organization
                <span className="absolute -bottom-1 left-0 w-0 h-0.5 bg-purple-400 group-hover:w-full transition-all duration-300"></span>
              </Link>
            ) : (
              <Link
                to="/register-org"
                className="text-gray-300 hover:text-white text-lg font-medium relative group"
              >
                Register as Organization
                <span className="absolute -bottom-1 left-0 w-0 h-0.5 bg-purple-400 group-hover:w-full transition-all duration-300"></span>
              </Link>
            )}
            <button onClick={handleLogout} className="text-red-400 hover:text-white text-lg font-medium relative group">
              Logout
              <span className="absolute -bottom-1 left-0 w-0 h-0.5 bg-purple-400 group-hover:w-full transition-all duration-300"></span>
            </button>
          </>
        )}

        {/* -------- AUTHENTICATED -------- */}
        {viewerType === 'authenticated' && hasProfile && (
          <>
            {(isOrgDashboardPage || isOrgRegisterPage) ? (
              <button
                onClick={handleBackToProfile}
                className="text-gray-300 hover:text-white text-lg font-medium relative group"
              >
                Back to Profile
                <span className="absolute -bottom-1 left-0 w-0 h-0.5 bg-purple-400 group-hover:w-full transition-all duration-300"></span>
              </button>
            ) : orgId ? (
              <Link
                to={`/org-dashboard/${orgId}`}
                className="text-purple-300 hover:text-white text-lg font-medium relative group"
              >
                Go to Organization
                <span className="absolute -bottom-1 left-0 w-0 h-0.5 bg-purple-400 group-hover:w-full transition-all duration-300"></span>
              </Link>
            ) : (
              <Link
                to="/register-org"
                className="text-gray-300 hover:text-white text-lg font-medium relative group"
              >
                Register as Organization
                <span className="absolute -bottom-1 left-0 w-0 h-0.5 bg-purple-400 group-hover:w-full transition-all duration-300"></span>
              </Link>
            )}
            <button onClick={handleLogout} className="text-red-400 hover:text-white text-lg font-medium relative group">
              Logout
              <span className="absolute -bottom-1 left-0 w-0 h-0.5 bg-purple-400 group-hover:w-full transition-all duration-300"></span>
            </button>
          </>
        )}

        {/* -------- GUEST -------- */}
        {viewerType === 'guest' && (
        <>
        <Link to="/login" className="text-gray-300 hover:text-white text-lg font-medium">Login</Link>
        <Link to="/signup" className="text-gray-300 hover:text-white text-lg font-medium">Sign Up</Link>
        </>
)}

      </div>
    </nav>
  );
};

export default Header;
