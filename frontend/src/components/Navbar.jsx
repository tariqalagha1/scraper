import React from 'react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import HubRoundedIcon from '@mui/icons-material/HubRounded';
import PlayArrowRoundedIcon from '@mui/icons-material/PlayArrowRounded';
import SettingsSuggestRoundedIcon from '@mui/icons-material/SettingsSuggestRounded';
import DownloadRoundedIcon from '@mui/icons-material/DownloadRounded';
import LogoutRoundedIcon from '@mui/icons-material/LogoutRounded';
import { useAuth } from '../context/AuthContext';

const navLinkClass = ({ isActive }) =>
  `rounded-full px-4 py-2 text-sm transition ${
    isActive
      ? 'border border-accent/20 bg-accentSoft text-accent'
      : 'border border-transparent text-textMuted hover:border-white/10 hover:bg-white/5 hover:text-textMain'
  }`;

const Navbar = () => {
  const navigate = useNavigate();
  const { isAuthenticated, logout } = useAuth();

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  return (
    <header className="sticky top-0 z-50 border-b border-white/10 bg-surface/90 backdrop-blur-xl">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4 lg:px-8">
        <Link to={isAuthenticated ? '/dashboard' : '/'} className="flex items-center gap-4">
          <div className="flex h-11 w-11 items-center justify-center rounded-2xl border border-accent/30 bg-accentSoft text-sm font-semibold text-accent shadow-sm">
            <HubRoundedIcon fontSize="small" />
          </div>
          <div>
            <p className="text-sm font-semibold uppercase tracking-[0.18em] text-accent">AgentCore</p>
            <p className="text-sm text-textMuted">AI Extraction Engine</p>
          </div>
        </Link>

        {isAuthenticated ? (
          <nav className="flex items-center gap-2 rounded-full border border-white/10 bg-surfaceAlt/80 px-2 py-2 shadow-sm">
            <NavLink to="/dashboard" className={navLinkClass}>
              <span className="inline-flex items-center gap-2">
                <PlayArrowRoundedIcon sx={{ fontSize: 18 }} />
                Run
              </span>
            </NavLink>
            <NavLink to="/settings" className={navLinkClass}>
              <span className="inline-flex items-center gap-2">
                <SettingsSuggestRoundedIcon sx={{ fontSize: 18 }} />
                AI Integrations
              </span>
            </NavLink>
            <NavLink to="/exports" className={navLinkClass}>
              <span className="inline-flex items-center gap-2">
                <DownloadRoundedIcon sx={{ fontSize: 18 }} />
                Exports
              </span>
            </NavLink>
            <button
              type="button"
              onClick={handleLogout}
              className="rounded-full border border-white/10 px-4 py-2 text-sm text-textMuted transition hover:border-accent/40 hover:text-textMain"
            >
              <span className="inline-flex items-center gap-2">
                <LogoutRoundedIcon sx={{ fontSize: 18 }} />
                Logout
              </span>
            </button>
          </nav>
        ) : (
          <div className="flex items-center gap-3">
            <Link className="rounded-full px-4 py-2 text-sm text-textMuted transition hover:text-textMain" to="/login">
              Login
            </Link>
            <Link
              className="rounded-full bg-accent px-5 py-2 text-sm font-medium text-bg shadow-glow transition hover:brightness-110"
              to="/login"
            >
              Create account
            </Link>
          </div>
        )}
      </div>
    </header>
  );
};

export default Navbar;
