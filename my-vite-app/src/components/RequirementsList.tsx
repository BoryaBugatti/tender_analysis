import React from 'react';
import { CheckCircle2 } from 'lucide-react';
import type { Requirement } from "./types";

interface RequirementsListProps {
  requirements: Requirement[];
  textClass: string;
  mutedClass: string;
  isDark: boolean;
}

const RequirementsList: React.FC<RequirementsListProps> = ({
  requirements,
  textClass,
  mutedClass,
  isDark,
}) => {
  return (
    <div className="mb-6">
      <h3 className={`text-lg font-semibold ${textClass} mb-4`}>Требования</h3>
      <div className="space-y-2">
        {requirements.map((req, idx) => (
          <div
            key={idx}
            className={`flex items-center justify-between p-3 rounded-lg ${
              isDark ? 'bg-gray-700' : 'bg-gray-100'
            }`}
          >
            <div className="flex items-center space-x-3">
              <CheckCircle2
                className={
                  req.status === 'met'
                    ? 'text-green-500'
                    : req.status === 'partial'
                    ? 'text-yellow-500'
                    : 'text-red-500'
                }
                size={20}
              />
              <span className={textClass}>{req.title}</span>
            </div>
            <span
              className={`text-sm px-3 py-1 rounded-full ${
                isDark ? 'bg-gray-600' : 'bg-white'
              } ${mutedClass}`}
            >
              {req.type}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
};

export default RequirementsList;
