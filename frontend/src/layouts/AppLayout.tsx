import React, { useEffect, useState } from 'react';
import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom';
import {
  ChevronDown,
  ChevronRight,
  CloudSun,
  FlaskConical,
  FolderKanban,
  HelpCircle,
  LayoutDashboard,
  Leaf,
  LogOut,
  Monitor,
  Smartphone,
  Sprout,
  Tractor,
  TrendingUp,
  User,
  Wifi,
  WifiOff,
  Wrench,
  X,
} from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { useI18n } from '../hooks/useI18n';
import { useOnlineStatus } from '../hooks/useOnlineStatus';
import { LanguageToggle } from '../components/LanguageToggle';

export const AppLayout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, logout } = useAuth();
  const { t } = useI18n();
  const isOnline = useOnlineStatus();
  const navigate = useNavigate();
  const location = useLocation();

  const isCropToolRoute =
    location.pathname.startsWith('/disease-detection') ||
    location.pathname.startsWith('/soil-analyzer') ||
    location.pathname.startsWith('/yield-prediction');

  const [cropToolsOpen, setCropToolsOpen] = useState<boolean>(isCropToolRoute);
  const [mobileToolsSheet, setMobileToolsSheet] = useState<boolean>(false);
  const [mobileAccountSheet, setMobileAccountSheet] = useState<boolean>(false);
  const [mobilePreviewMode, setMobilePreviewMode] = useState<boolean>(
    () => localStorage.getItem('kisan_mobile_ui') === 'true'
  );

  useEffect(() => {
    if (isCropToolRoute) {
      setCropToolsOpen(true);
    }
  }, [isCropToolRoute]);

  const toggleMobileUi = () => {
    setMobilePreviewMode((prev) => {
      const next = !prev;
      localStorage.setItem('kisan_mobile_ui', String(next));
      return next;
    });
  };

  const cropToolLinks = [
    { to: '/disease-detection', label: t('nav.disease'), desc: 'Check a crop leaf photo', icon: Leaf },
    { to: '/soil-analyzer', label: t('nav.soil'), desc: 'Upload report or enter soil values', icon: FlaskConical },
    { to: '/yield-prediction', label: t('nav.yield'), desc: 'Calculate expected harvest', icon: TrendingUp },
  ];

  const pageTitleMap: Record<string, string> = {
    '/dashboard': t('nav.dashboard'),
    '/farms': t('nav.farms'),
    '/disease-detection': t('nav.disease'),
    '/soil-analyzer': t('nav.soil'),
    '/yield-prediction': t('nav.yield'),
    '/weather': t('nav.weather'),
    '/history': t('nav.history'),
    '/help': t('nav.help'),
    '/profile': t('nav.profile'),
  };

  const currentPageTitle = pageTitleMap[location.pathname] || t('appName');

  const handleLogout = () => {
    setMobileAccountSheet(false);
    logout();
    navigate('/login');
  };

  const navLinkClass = ({ isActive }: { isActive: boolean }) =>
    `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
      isActive
        ? 'bg-[#2D5A34] text-white'
        : 'text-[#DCE5DA] hover:bg-white/10 hover:text-white'
    }`;

  return (
    <div className="min-h-screen bg-[#FAF8F2] text-[#262924] relative">
      {/* Subtle real field farmer background image */}
      <div
        aria-hidden="true"
        className="no-print fixed inset-0 pointer-events-none bg-cover bg-center opacity-[0.045]"
        style={{ backgroundImage: "url('/images/farmer-hero.jpg')" }}
      />

      <div
        className={`relative z-10 min-h-screen flex ${
          mobilePreviewMode
            ? 'justify-center py-0 md:py-4 px-0 md:px-4'
            : 'flex-col md:flex-row'
        }`}
      >
        {/* Desktop Sidebar (Hidden when Mobile UI preview mode is active) */}
        {!mobilePreviewMode && (
          <aside className="no-print hidden md:flex md:w-64 md:flex-col md:fixed md:inset-y-0 bg-[#1E3B23] text-white border-r border-[#162C1A] z-20">
            <div className="flex items-center gap-3 px-5 py-4 border-b border-white/10">
              <div className="h-9 w-9 rounded-lg bg-[#2D5A34] flex items-center justify-center shrink-0">
                <Sprout className="h-5 w-5 text-[#E9EFE6]" />
              </div>
              <div className="min-w-0">
                <Link to="/" className="text-base font-bold tracking-tight block truncate">
                  Kisan Sahayak
                </Link>
                <span className="text-[11px] text-[#C8D7C5] block truncate">
                  Smart Farming Portal
                </span>
              </div>
            </div>

            <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
              <NavLink to="/dashboard" className={navLinkClass}>
                <LayoutDashboard className="h-4 w-4 shrink-0" />
                <span>{t('nav.dashboard')}</span>
              </NavLink>

              <NavLink to="/farms" className={navLinkClass}>
                <Tractor className="h-4 w-4 shrink-0" />
                <span>{t('nav.farms')}</span>
              </NavLink>

              {/* Expandable Crop Tools Group */}
              <div>
                <button
                  type="button"
                  onClick={() => setCropToolsOpen((v) => !v)}
                  className={`w-full flex items-center justify-between px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                    isCropToolRoute
                      ? 'bg-white/10 text-white'
                      : 'text-[#DCE5DA] hover:bg-white/10 hover:text-white'
                  }`}
                >
                  <span className="flex items-center gap-3">
                    <Wrench className="h-4 w-4 shrink-0" />
                    <span>{t('nav.cropTools')}</span>
                  </span>
                  {cropToolsOpen ? (
                    <ChevronDown className="h-4 w-4" />
                  ) : (
                    <ChevronRight className="h-4 w-4" />
                  )}
                </button>

                {cropToolsOpen && (
                  <div className="mt-1 ml-4 pl-3 border-l border-white/15 space-y-1">
                    {cropToolLinks.map(({ to, label, icon: Icon }) => (
                      <NavLink key={to} to={to} className={navLinkClass}>
                        <Icon className="h-4 w-4 shrink-0" />
                        <span>{label}</span>
                      </NavLink>
                    ))}
                  </div>
                )}
              </div>

              <NavLink to="/weather" className={navLinkClass}>
                <CloudSun className="h-4 w-4 shrink-0" />
                <span>{t('nav.weather')}</span>
              </NavLink>

              <NavLink to="/history" className={navLinkClass}>
                <FolderKanban className="h-4 w-4 shrink-0" />
                <span>{t('nav.history')}</span>
              </NavLink>
            </nav>

            {/* Bottom Help & Account Card */}
            <div className="p-3 border-t border-white/10 space-y-2.5">
              <NavLink to="/help" className={navLinkClass}>
                <HelpCircle className="h-4 w-4 shrink-0" />
                <span>{t('nav.help')}</span>
              </NavLink>

              <div className="rounded-xl bg-white/10 p-3 space-y-2.5">
                {user && (
                  <div className="text-xs">
                    <div className="font-semibold text-white truncate">{user.full_name}</div>
                    <div className="text-[#C8D7C5] truncate">
                      {user.district ? `${user.district}, ${user.state || ''}` : user.email}
                    </div>
                  </div>
                )}
                <div className="grid grid-cols-2 gap-2">
                  <NavLink
                    to="/profile"
                    className={({ isActive }) =>
                      `flex items-center justify-center gap-1.5 px-2.5 py-2 rounded-lg text-xs font-medium ${
                        isActive
                          ? 'bg-[#2D5A34] text-white'
                          : 'bg-white/10 hover:bg-white/20 text-[#E9EFE6]'
                      }`
                    }
                  >
                    <User className="h-3.5 w-3.5" />
                    <span>{t('nav.profile')}</span>
                  </NavLink>
                  <button
                    type="button"
                    onClick={handleLogout}
                    className="flex items-center justify-center gap-1.5 px-2.5 py-2 rounded-lg bg-white/10 hover:bg-white/20 text-xs font-medium text-[#E9EFE6]"
                  >
                    <LogOut className="h-3.5 w-3.5" />
                    <span>{t('nav.logout')}</span>
                  </button>
                </div>
              </div>
            </div>
          </aside>
        )}

        {/* Main Shell (Full-width Desktop OR Centered Mobile UI Frame) */}
        <div
          className={
            mobilePreviewMode
              ? 'w-full max-w-[430px] min-h-screen md:min-h-[820px] bg-[#FAF8F2] md:border-4 md:border-[#1E3B23]/20 md:rounded-[28px] md:shadow-xl flex flex-col overflow-hidden relative pb-20'
              : 'flex-1 md:pl-64 flex flex-col min-h-screen pb-20 md:pb-6'
          }
        >
          {/* Top Bar */}
          <header className="no-print sticky top-0 z-30 bg-white border-b border-[#E2E0D6] px-4 py-3 flex items-center justify-between gap-2">
            <div className="flex items-center gap-2.5 min-w-0">
              <div
                className={`${
                  mobilePreviewMode ? 'flex' : 'flex md:hidden'
                } h-8 w-8 rounded-lg bg-[#2D5A34] items-center justify-center shrink-0`}
              >
                <Sprout className="h-4 w-4 text-white" />
              </div>
              <div className="min-w-0">
                <h2 className="font-bold text-[#1E3B23] text-sm sm:text-base truncate">
                  {currentPageTitle}
                </h2>
              </div>
            </div>

            <div className="flex items-center gap-2 shrink-0">
              {/* Mobile UI Switcher Button */}
              <button
                type="button"
                onClick={toggleMobileUi}
                className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border border-[#D6D3C7] bg-[#FAF8F2] hover:bg-[#EBF2EA] text-xs font-semibold text-[#1E3B23] min-h-[36px]"
                title={mobilePreviewMode ? 'Switch to Desktop UI' : 'Switch to Mobile UI'}
              >
                {mobilePreviewMode ? (
                  <>
                    <Monitor className="h-3.5 w-3.5 text-[#2D5A34]" />
                    <span>Desktop UI</span>
                  </>
                ) : (
                  <>
                    <Smartphone className="h-3.5 w-3.5 text-[#2D5A34]" />
                    <span className="hidden sm:inline">Mobile UI</span>
                  </>
                )}
              </button>

              <span
                className={`inline-flex items-center gap-1 px-2 py-1 rounded-full text-[11px] font-medium ${
                  isOnline ? 'bg-[#EBF2EA] text-[#1E3B23]' : 'bg-amber-100 text-[#8B5228]'
                }`}
              >
                {isOnline ? <Wifi className="h-3 w-3" /> : <WifiOff className="h-3 w-3" />}
                <span className="hidden sm:inline">{isOnline ? 'Online' : 'Offline'}</span>
              </span>

              <LanguageToggle />
            </div>
          </header>

          {!isOnline && (
            <div className="no-print bg-amber-50 border-b border-amber-200 px-4 py-2 text-xs text-[#8B5228] flex items-center gap-2">
              <WifiOff className="h-4 w-4 shrink-0" />
              <span>{t('common.offlineMode')}</span>
            </div>
          )}

          <main className="flex-1 p-4 md:p-6 max-w-6xl w-full mx-auto">{children}</main>

          {/* Mobile Crop Tools Sheet */}
          {mobileToolsSheet && (
            <div
              className={`no-print ${
                mobilePreviewMode ? 'absolute' : 'fixed md:hidden'
              } inset-0 z-50 flex flex-col justify-end bg-black/40`}
            >
              <div
                className="flex-1"
                onClick={() => setMobileToolsSheet(false)}
                aria-hidden="true"
              />
              <div className="bg-white rounded-t-2xl p-5 pb-7 space-y-3 border-t border-[#E2E0D6]">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-[#1E3B23]">{t('nav.cropTools')}</span>
                  <button
                    type="button"
                    onClick={() => setMobileToolsSheet(false)}
                    className="p-1.5 rounded-lg bg-[#FAF8F2]"
                  >
                    <X className="h-4 w-4" />
                  </button>
                </div>
                <div className="space-y-2.5">
                  {cropToolLinks.map(({ to, label, desc, icon: Icon }) => (
                    <NavLink
                      key={to}
                      to={to}
                      onClick={() => setMobileToolsSheet(false)}
                      className={({ isActive }) =>
                        `flex items-center gap-3.5 p-3.5 rounded-xl border min-h-[58px] transition-colors ${
                          isActive
                            ? 'bg-[#EBF2EA] border-[#2D5A34] text-[#1E3B23]'
                            : 'bg-[#FAF8F2] border-[#E2E0D6] text-[#262924]'
                        }`
                      }
                    >
                      <div className="h-10 w-10 rounded-lg bg-[#2D5A34] text-white flex items-center justify-center shrink-0">
                        <Icon className="h-5 w-5" />
                      </div>
                      <div className="min-w-0">
                        <div className="text-sm font-bold leading-tight">{label}</div>
                        <div className="text-xs text-gray-600 mt-0.5">{desc}</div>
                      </div>
                    </NavLink>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* Mobile Account & Help Sheet */}
          {mobileAccountSheet && (
            <div
              className={`no-print ${
                mobilePreviewMode ? 'absolute' : 'fixed md:hidden'
              } inset-0 z-50 flex flex-col justify-end bg-black/40`}
            >
              <div
                className="flex-1"
                onClick={() => setMobileAccountSheet(false)}
                aria-hidden="true"
              />
              <div className="bg-white rounded-t-2xl p-5 pb-7 space-y-3 border-t border-[#E2E0D6]">
                <div className="flex items-center justify-between border-b border-[#E2E0D6] pb-3">
                  <div>
                    <div className="font-bold text-[#1E3B23]">{user?.full_name}</div>
                    <div className="text-xs text-gray-500">{user?.email}</div>
                  </div>
                  <button
                    type="button"
                    onClick={() => setMobileAccountSheet(false)}
                    className="p-1.5 rounded-lg bg-[#FAF8F2]"
                  >
                    <X className="h-4 w-4" />
                  </button>
                </div>

                <div className="space-y-2">
                  <NavLink
                    to="/history"
                    onClick={() => setMobileAccountSheet(false)}
                    className={({ isActive }) =>
                      `flex items-center gap-3 p-3.5 rounded-xl border text-sm font-semibold min-h-[50px] ${
                        isActive
                          ? 'bg-[#EBF2EA] border-[#2D5A34] text-[#1E3B23]'
                          : 'bg-[#FAF8F2] border-[#E2E0D6] text-[#1E3B23]'
                      }`
                    }
                  >
                    <FolderKanban className="h-5 w-5 text-[#2D5A34]" />
                    <span>{t('nav.history')}</span>
                  </NavLink>
                  <div className="grid grid-cols-2 gap-2.5">
                    <NavLink
                      to="/profile"
                      onClick={() => setMobileAccountSheet(false)}
                      className="flex items-center justify-center gap-2 p-3 rounded-xl border border-[#E2E0D6] bg-[#FAF8F2] text-sm font-semibold text-[#1E3B23] min-h-[48px]"
                    >
                      <User className="h-4 w-4 text-[#2D5A34]" />
                      <span>{t('nav.profile')}</span>
                    </NavLink>
                    <NavLink
                      to="/help"
                      onClick={() => setMobileAccountSheet(false)}
                      className="flex items-center justify-center gap-2 p-3 rounded-xl border border-[#E2E0D6] bg-[#FAF8F2] text-sm font-semibold text-[#1E3B23] min-h-[48px]"
                    >
                      <HelpCircle className="h-4 w-4 text-[#2D5A34]" />
                      <span>{t('nav.help')}</span>
                    </NavLink>
                  </div>
                </div>

                <button
                  type="button"
                  onClick={handleLogout}
                  className="w-full flex items-center justify-center gap-2 py-3 rounded-xl bg-red-50 border border-red-200 text-red-700 font-semibold text-sm"
                >
                  <LogOut className="h-4 w-4" />
                  <span>{t('nav.logout')}</span>
                </button>
              </div>
            </div>
          )}

          {/* Dedicated Mobile Bottom Navigation */}
          <nav
            aria-label="Mobile bottom navigation"
            className={`no-print ${
              mobilePreviewMode ? 'absolute' : 'fixed md:hidden'
            } bottom-0 inset-x-0 z-40 bg-white border-t border-[#E2E0D6] grid grid-cols-5 px-1 py-1.5`}
          >
            <NavLink
              to="/dashboard"
              className={({ isActive }) =>
                `flex flex-col items-center justify-center py-1 rounded-lg text-[11px] font-medium ${
                  isActive ? 'text-[#2D5A34] font-semibold' : 'text-gray-600'
                }`
              }
            >
              <LayoutDashboard className="h-4 w-4 mb-0.5" />
              <span className="truncate max-w-full">{t('nav.dashboard')}</span>
            </NavLink>

            <NavLink
              to="/farms"
              className={({ isActive }) =>
                `flex flex-col items-center justify-center py-1 rounded-lg text-[11px] font-medium ${
                  isActive ? 'text-[#2D5A34] font-semibold' : 'text-gray-600'
                }`
              }
            >
              <Tractor className="h-4 w-4 mb-0.5" />
              <span className="truncate max-w-full">{t('nav.farms')}</span>
            </NavLink>

            <button
              type="button"
              onClick={() => setMobileToolsSheet(true)}
              className={`flex flex-col items-center justify-center py-1 rounded-lg text-[11px] font-medium ${
                isCropToolRoute ? 'text-[#2D5A34] font-semibold' : 'text-gray-600'
              }`}
            >
              <Wrench className="h-4 w-4 mb-0.5" />
              <span className="truncate max-w-full">{t('nav.cropTools')}</span>
            </button>

            <NavLink
              to="/weather"
              className={({ isActive }) =>
                `flex flex-col items-center justify-center py-1 rounded-lg text-[11px] font-medium ${
                  isActive ? 'text-[#2D5A34] font-semibold' : 'text-gray-600'
                }`
              }
            >
              <CloudSun className="h-4 w-4 mb-0.5" />
              <span className="truncate max-w-full">{t('nav.weather')}</span>
            </NavLink>

            <button
              type="button"
              onClick={() => setMobileAccountSheet(true)}
              className={`flex flex-col items-center justify-center py-1 rounded-lg text-[11px] font-medium ${
                mobileAccountSheet ||
                location.pathname.startsWith('/history') ||
                location.pathname.startsWith('/profile') ||
                location.pathname.startsWith('/help')
                  ? 'text-[#2D5A34] font-semibold'
                  : 'text-gray-600'
              }`}
            >
              <FolderKanban className="h-4 w-4 mb-0.5" />
              <span className="truncate max-w-full">More</span>
            </button>
          </nav>
        </div>
      </div>
    </div>
  );
};
