// src/components/Footer.tsx

import React from 'react';

interface FooterProps {
  isDark: boolean;
  mutedClass: string;
}

const Footer: React.FC<FooterProps> = ({ isDark, mutedClass }) => {
  return (
    <footer
      className={`${
        isDark ? 'bg-gray-800 border-gray-700' : 'bg-white border-gray-200'
      } border-t mt-12`}
    >
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
        <p className={`text-center ${mutedClass}`}>
          ⚡ Анализ тендеров с помощью AI • Powered by ru-GPT2
        </p>
      </div>
    </footer>
  );
};

export default Footer;
