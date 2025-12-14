// RecomendationsList.tsx
import React from 'react';
import { Lightbulb } from 'lucide-react';

interface RecommendationsListProps {
  recommendations: string[];
  textClass: string;
  mutedClass: string;
  isDark: boolean;
}

const RecomendationsList: React.FC<RecommendationsListProps> = ({
  recommendations,
  textClass,
  mutedClass,
  isDark,
}) => {
  // Если рекомендаций нет - не показываем компонент
  if (!recommendations || recommendations.length === 0) {
    return null;
  }

  return (
    <div className="space-y-4">
      <h4 className={`text-lg font-bold ${textClass} mb-4 flex items-center gap-2`}>
        <Lightbulb size={20} className="text-yellow-500" />
        Рекомендации
      </h4>
      <div className="space-y-3">
        {recommendations.map((rec, idx) => (
          <div
            key={idx}
            className={`${
              isDark ? 'bg-gray-700' : 'bg-gray-100'
            } p-4 rounded-lg flex items-start gap-3 hover:bg-opacity-80 transition`}
          >
            <div className="flex-shrink-0 mt-1">
              <div className="w-6 h-6 rounded-full bg-yellow-500/20 flex items-center justify-center">
                <span className="text-yellow-500 font-bold text-sm">{idx + 1}</span>
              </div>
            </div>
            <p className={`${textClass} flex-1 leading-relaxed`}>{rec}</p>
          </div>
        ))}
      </div>
    </div>
  );
};

export default RecomendationsList;
