import React from 'react';
import { BarChart3, TrendingUp, AlertTriangle } from 'lucide-react';
import type { Stats } from './types';

interface StatsCardsProps {
  stats: Stats;
  cardClass: string;
  mutedClass: string;
  textClass: string;
}

const StatsCards: React.FC<StatsCardsProps> = ({
  stats,
  cardClass,
  mutedClass,
  textClass,
}) => {
  const cards = [
    {
      label: 'Проведено анализов',
      value: stats.totalAnalyses,
      icon: BarChart3,
      iconColor: 'text-blue-500',
    },
    {
      label: 'Среднее соответствие',
      value: `${stats.avgMatch}%`,
      icon: TrendingUp,
      iconColor: 'text-green-500',
    },
    {
      label: 'Высокие риски',
      value: stats.highRiskCount,
      icon: AlertTriangle,
      iconColor: 'text-red-500',
    },
  ];

  return (
    <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
      {cards.map((card, index) => (
        <div key={index} className={`${cardClass} border rounded-xl p-6`}>
          <div className="flex items-center justify-between">
            <div>
              <p className={mutedClass}>{card.label}</p>
              <p className={`text-3xl font-bold ${textClass} mt-2`}>
                {card.value}
              </p>
            </div>
            <card.icon className={card.iconColor} size={40} />
          </div>
        </div>
      ))}
    </div>
  );
};

export default StatsCards;
