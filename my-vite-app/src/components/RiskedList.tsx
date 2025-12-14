// RiskedList.tsx
import React from 'react';
import { AlertTriangle } from 'lucide-react';
import type { Risk } from './types';

interface RisksListProps {
  risks: Risk[];
  textClass: string;
  mutedClass: string;
  isDark: boolean; // ← Добавлено
}

const RiskedList: React.FC<RisksListProps> = ({
  risks,
  textClass,
  mutedClass,
  isDark, // ← Добавлено
}) => {
  // Если рисков нет - не показываем компонент
  if (!risks || risks.length === 0) {
    return null;
  }

  return (
    <div className="mb-6">
      <h3 className={`text-lg font-bold ${textClass} mb-4 flex items-center gap-2`}>
        <AlertTriangle size={20} className="text-orange-500" />
        Риски и уязвимые места
      </h3>
      <div className="space-y-3">
        {risks.map((risk, idx) => (
          <div
            key={idx}
            className={`p-4 rounded-lg border-l-4 transition ${
              risk.level === 'high'
                ? `border-red-500 ${isDark ? 'bg-red-900/20' : 'bg-red-50'}`
                : risk.level === 'medium'
                ? `border-yellow-500 ${isDark ? 'bg-yellow-900/20' : 'bg-yellow-50'}`
                : `border-green-500 ${isDark ? 'bg-green-900/20' : 'bg-green-50'}`
            }`}
          >
            <div className="flex items-start gap-3">
              <AlertTriangle
                className={`flex-shrink-0 mt-1 ${
                  risk.level === 'high'
                    ? 'text-red-500'
                    : risk.level === 'medium'
                    ? 'text-yellow-500'
                    : 'text-green-500'
                }`}
                size={20}
              />
              <div className="flex-1">
                <div className="flex items-center gap-2 mb-1">
                  <p className={`font-semibold ${textClass}`}>{risk.title}</p>
                  <span
                    className={`px-2 py-0.5 rounded text-xs font-semibold ${
                      risk.level === 'high'
                        ? 'bg-red-500 text-white'
                        : risk.level === 'medium'
                        ? 'bg-yellow-500 text-white'
                        : 'bg-green-500 text-white'
                    }`}
                  >
                    {risk.level === 'high'
                      ? 'Высокий'
                      : risk.level === 'medium'
                      ? 'Средний'
                      : 'Низкий'}
                  </span>
                </div>
                <p className={`${mutedClass} text-sm leading-relaxed`}>
                  {risk.description}
                </p>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export default RiskedList;
