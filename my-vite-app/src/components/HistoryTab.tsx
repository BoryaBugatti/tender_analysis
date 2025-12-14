import React, { useState } from 'react';
import { Search, Filter, Trash2, TrendingUp, TrendingDown } from 'lucide-react';
import type { AnalysisResult } from './types';

interface HistoryTabProps {
  analysisResults: AnalysisResult[];
  onDeleteResult: (id: string) => void;
  onViewResult: (result: AnalysisResult) => void;
  cardClass: string;
  textClass: string;
  mutedClass: string;
  hoverClass: string;
}

const HistoryTab: React.FC<HistoryTabProps> = ({
  analysisResults,
  onDeleteResult,
  onViewResult,
  cardClass,
  textClass,
  mutedClass,
  hoverClass,
}) => {
  const [searchQuery, setSearchQuery] = useState('');
  const [filterLevel, setFilterLevel] = useState<'all' | 'high' | 'medium' | 'low'>('all');

  // Фильтрация результатов
  const filteredResults = analysisResults.filter((result) => {
    const matchesSearch =
      result.tenderName.toLowerCase().includes(searchQuery.toLowerCase()) ||
      result.companyName.toLowerCase().includes(searchQuery.toLowerCase());

    const matchesFilter =
      filterLevel === 'all' ||
      (filterLevel === 'high' && result.matchPercentage >= 80) ||
      (filterLevel === 'medium' && result.matchPercentage >= 50 && result.matchPercentage < 80) ||
      (filterLevel === 'low' && result.matchPercentage < 50);

    return matchesSearch && matchesFilter;
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row gap-4">
        <div className="flex-1 relative">
          <Search className={`absolute left-3 top-1/2 transform -translate-y-1/2 ${mutedClass}`} size={20} />
          <input
            type="text"
            placeholder="Поиск по названию тендера или компании..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className={`w-full pl-10 pr-4 py-2 rounded-lg border ${cardClass} ${textClass} focus:outline-none focus:ring-2 focus:ring-blue-500`}
          />
        </div>

        <div className="flex gap-2">
          <button
            onClick={() => setFilterLevel('all')}
            className={`px-4 py-2 rounded-lg transition ${
              filterLevel === 'all'
                ? 'bg-blue-600 text-white'
                : `${cardClass} ${textClass} ${hoverClass}`
            }`}
          >
            Все
          </button>
          <button
            onClick={() => setFilterLevel('high')}
            className={`px-4 py-2 rounded-lg transition ${
              filterLevel === 'high'
                ? 'bg-green-600 text-white'
                : `${cardClass} ${textClass} ${hoverClass}`
            }`}
          >
            Высокие
          </button>
          <button
            onClick={() => setFilterLevel('medium')}
            className={`px-4 py-2 rounded-lg transition ${
              filterLevel === 'medium'
                ? 'bg-yellow-600 text-white'
                : `${cardClass} ${textClass} ${hoverClass}`
            }`}
          >
            Средние
          </button>
          <button
            onClick={() => setFilterLevel('low')}
            className={`px-4 py-2 rounded-lg transition ${
              filterLevel === 'low'
                ? 'bg-red-600 text-white'
                : `${cardClass} ${textClass} ${hoverClass}`
            }`}
          >
            Низкие
          </button>
        </div>
      </div>

      {filteredResults.length === 0 ? (
        <div className={`${cardClass} border rounded-lg p-12 text-center`}>
          <Filter className={`${mutedClass} mx-auto mb-4`} size={48} />
          <h3 className={`${textClass} text-xl font-semibold mb-2`}>История пуста</h3>
          <p className={mutedClass}>
            {searchQuery || filterLevel !== 'all'
              ? 'Не найдено результатов по вашему запросу'
              : 'Проведите первый анализ'}
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {filteredResults.map((result) => (
            <div
              key={result.id}
              className={`${cardClass} border rounded-lg p-6 ${hoverClass} cursor-pointer transition`}
              onClick={() => onViewResult(result)}
            >
              <div className="flex items-start justify-between">
                <div className="flex-1">
                  <div className="flex items-center gap-3 mb-2">
                    <h3 className={`${textClass} text-lg font-semibold`}>
                      {result.tenderName}
                    </h3>
                    <div
                      className={`px-3 py-1 rounded-full text-sm font-semibold ${
                        result.matchPercentage >= 80
                          ? 'bg-green-100 text-green-700'
                          : result.matchPercentage >= 50
                          ? 'bg-yellow-100 text-yellow-700'
                          : 'bg-red-100 text-red-700'
                      }`}
                    >
                      {result.matchPercentage >= 80 ? (
                        <TrendingUp className="inline mr-1" size={16} />
                      ) : (
                        <TrendingDown className="inline mr-1" size={16} />
                      )}
                      {result.matchPercentage}%
                    </div>
                  </div>

                  <p className={`${mutedClass} text-sm mb-3`}>
                    Компания: {result.companyName}
                  </p>

                  <div className="flex items-center gap-4 text-sm">
                    <span className={mutedClass}>
                      Требований: {result.requirements.length}
                    </span>
                    <span className={mutedClass}>
                      Рисков: {result.risks.length}
                    </span>
                    <span className={mutedClass}>
                      {new Date(result.timestamp).toLocaleDateString('ru-RU', {
                        day: '2-digit',
                        month: '2-digit',
                        year: 'numeric',
                        hour: '2-digit',
                        minute: '2-digit',
                      })}
                    </span>
                  </div>
                </div>

                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    onDeleteResult(result.id);
                  }}
                  className={`${hoverClass} p-2 rounded transition`}
                >
                  <Trash2 className="w-5 h-5 text-red-400" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

export default HistoryTab;
