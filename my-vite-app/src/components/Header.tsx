import React from 'react';
import { Bell, Settings, Menu as MenuIcon, X, Lightbulb } from 'lucide-react';

interface HeaderProps {
  darkMode: boolean;
  setDarkMode: (value: boolean) => void;
  mobileMenuOpen: boolean;
  setMobileMenuOpen: (value: boolean) => void;
  isDark: boolean;
  textClass: string;
  mutedClass: string;
  hoverClass: string;
}

const Header: React.FC<HeaderProps> = ({
  darkMode,
  setDarkMode,
  mobileMenuOpen,
  setMobileMenuOpen,
  isDark,
  textClass,
  mutedClass,
  hoverClass,
}) => {
  return (
    <header
      className={`${
        isDark ? 'bg-gray-800 border-gray-700' : 'bg-white border-gray-200'
      } border-b sticky top-0 z-50`}
    >
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between items-center h-16">
          <div className="flex items-center space-x-3">
            <Lightbulb className="text-blue-500" size={32} />
            <h1 className={`text-xl font-bold ${textClass}`}>
              Анализ Тендеров AI
            </h1>
          </div>

          <div className="flex items-center space-x-4">
            <button
              onClick={() => setDarkMode(!darkMode)}
              className={`p-2 rounded-lg ${hoverClass} transition-colors`}
            >
              {darkMode ? '🌙' : '☀️'}
            </button>

            <button className={`p-2 rounded-lg ${hoverClass} relative`}>
              <Bell size={20} className={mutedClass} />
              <span className="absolute top-1 right-1 w-2 h-2 bg-red-500 rounded-full"></span>
            </button>

            <button className={`p-2 rounded-lg ${hoverClass}`}>
              <Settings size={20} className={mutedClass} />
            </button>

            <button
              className="lg:hidden"
              onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            >
              {mobileMenuOpen ? (
                <X size={24} className={mutedClass} />
              ) : (
                <MenuIcon size={24} className={mutedClass} />
              )}
            </button>
          </div>
        </div>
      </div>
    </header>
  );
};

export default Header;
