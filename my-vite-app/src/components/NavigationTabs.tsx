// src/components/NavigationTabs.tsx

import React from 'react';
import { Upload, BarChart3, Clock } from 'lucide-react';

interface NavigationTabsProps {
  activeTab: 'upload' | 'analysis' | 'history';
  setActiveTab: (tab: 'upload' | 'analysis' | 'history') => void;
  isDark: boolean;
  mutedClass: string;
  hoverClass: string;
}

const NavigationTabs: React.FC<NavigationTabsProps> = ({
  activeTab,
  setActiveTab,
  isDark,
  mutedClass,
  hoverClass,
}) => {
  const tabs = [
    { id: 'upload' as const, label: 'Загрузка', icon: Upload },
    { id: 'analysis' as const, label: 'Анализ', icon: BarChart3 },
    { id: 'history' as const, label: 'История', icon: Clock },
  ];

  return (
    <div
      className={`${
        isDark ? 'bg-gray-800' : 'bg-white'
      } border-b ${isDark ? 'border-gray-700' : 'border-gray-200'}`}
    >
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <nav className="flex space-x-8">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center space-x-2 py-4 border-b-2 transition-colors ${
                activeTab === tab.id
                  ? 'border-blue-500 text-blue-500'
                  : `border-transparent ${mutedClass} ${hoverClass}`
              }`}
            >
              <tab.icon size={20} />
              <span className="font-medium">{tab.label}</span>
            </button>
          ))}
        </nav>
      </div>
    </div>
  );
};

export default NavigationTabs;
