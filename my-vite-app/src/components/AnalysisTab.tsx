// AnalysisTab.tsx
import React from 'react';
import { Download, BarChart3 } from 'lucide-react';
import type { AnalysisResult } from './types';
import RequirementsList from './RequirementsList';
import RiskedList from './RiskedList';
import RecommendationsList from './RecomendationsList';

interface AnalysisTabProps {
  result: AnalysisResult | null;
  onExport: (result: AnalysisResult) => void;
  onNavigateToUpload: () => void;
  cardClass: string;
  textClass: string;
  mutedClass: string;
  isDark: boolean;
}

const AnalysisTab: React.FC<AnalysisTabProps> = ({
  result,
  onExport,
  onNavigateToUpload,
  cardClass,
  textClass,
  mutedClass,
  isDark,
}) => {
  if (!result) {
    return (
      <div className={`${cardClass} border rounded-xl p-12 text-center`}>
        <BarChart3 className={`mx-auto ${mutedClass}`} size={64} />
        <p className={`${textClass} text-xl font-semibold mt-4`}>
          Нет результатов анализа
        </p>
        <p className={`${mutedClass} mt-2`}>
          Загрузите файлы и проведите анализ
        </p>
        <button
          onClick={onNavigateToUpload}
          className="mt-6 px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
        >
          Перейти к загрузке
        </button>
      </div>
    );
  }

  return (
    <div className={`${cardClass} border rounded-xl p-6`}>
      {/* Заголовок */}
      <div className="flex items-center justify-between mb-6">
        <h2 className={`text-2xl font-bold ${textClass}`}>Результат анализа</h2>
        <button
          onClick={() => onExport(result)}
          className="flex items-center space-x-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
        >
          <Download size={18} />
          <span>Экспорт</span>
        </button>
      </div>

      {/* Процент соответствия */}
      <div className="mb-8">
        <div className="flex items-center justify-between mb-2">
          <span className={mutedClass}>Процент соответствия</span>
          <span className={`text-4xl font-bold ${textClass}`}>
            {result.matchPercentage}%
          </span>
        </div>
        <div className="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-4">
          <div
            className={`h-4 rounded-full transition-all ${
              result.matchPercentage >= 80
                ? 'bg-green-500'
                : result.matchPercentage >= 50
                ? 'bg-yellow-500'
                : 'bg-red-500'
            }`}
            style={{ width: `${result.matchPercentage}%` }}
          ></div>
        </div>
      </div>

      {/* Информация о тендере и компании */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
        <div>
          <p className={mutedClass}>Тендер</p>
          <p className={`${textClass} font-medium mt-1`}>{result.tenderName}</p>
        </div>
        <div>
          <p className={mutedClass}>Компания</p>
          <p className={`${textClass} font-medium mt-1`}>{result.companyName}</p>
        </div>
      </div>

      {/* Требования */}
      {result.requirements && result.requirements.length > 0 && (
        <div className="mb-6">
          <RequirementsList
            requirements={result.requirements}
            textClass={textClass}
            mutedClass={mutedClass}
            isDark={isDark}
          />
        </div>
      )}

      {/* Риски */}
      {result.risks && result.risks.length > 0 && (
        <div className="mb-6">
          <RiskedList
            risks={result.risks}
            textClass={textClass}
            mutedClass={mutedClass}
            isDark={isDark}
          />
        </div>
      )}

      {/* Рекомендации - ИСПРАВЛЕНО ✅ */}
      {result.recommendations && result.recommendations.length > 0 && (
        <div className="mb-6">
          <RecommendationsList
            recommendations={result.recommendations}
            textClass={textClass}
            mutedClass={mutedClass}
            isDark={isDark}
          />
        </div>
      )}

      {/* Детальный анализ (если есть) */}
      {result.analysis && (
        <div className="mt-6">
          <h4 className={`text-lg font-bold ${textClass} mb-4`}>
            Детальный анализ
          </h4>
          <div
            className={`${
              isDark ? 'bg-gray-700' : 'bg-gray-100'
            } p-4 rounded-lg`}
          >
            <p className={`${textClass} whitespace-pre-wrap leading-relaxed`}>
              {result.analysis}
            </p>
          </div>
        </div>
      )}

      {/* Дата анализа */}
      <div className="mt-6 pt-6 border-t border-gray-700 text-center">
        <p className={`text-sm ${mutedClass}`}>
          Анализ проведён:{' '}
          {new Date(result.timestamp).toLocaleString('ru-RU', {
            day: '2-digit',
            month: '2-digit',
            year: 'numeric',
            hour: '2-digit',
            minute: '2-digit',
          })}
        </p>
      </div>
    </div>
  );
};

export default AnalysisTab;
