// AI.tsx
import React, { useState } from 'react';
import { FileUp, History } from 'lucide-react';
import { useAnalysis } from './useAnalysis';
import Header from './Header';
import StatsCards from './StatsCards';
import UploadTab from './UploadTab';
import HistoryTab from './HistoryTab';
import RequirementsList from './RequirementsList';
import RecommendationsList from './RecomendationsList';
import type { UploadedFile, TenderData, CompanyData, AnalysisResult } from './types';

function AI() {
  const [darkMode, setDarkMode] = useState(true);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [activeTab, setActiveTab] = useState<'upload' | 'history'>('upload');
  
  const [uploadedFiles, setUploadedFiles] = useState<UploadedFile[]>([]);
  const [selectedTender, setSelectedTender] = useState<string | null>(null);
  const [selectedCompany, setSelectedCompany] = useState<string | null>(null);
  
  const [selectedResult, setSelectedResult] = useState<AnalysisResult | null>(null);
  const [showResultModal, setShowResultModal] = useState(false);

  const { analysisResults, isAnalyzing, error, analyze, stats, removeResult } = useAnalysis();

  const handleFileUpload = (files: FileList, type: 'tender' | 'company') => {
    Array.from(files).forEach((file) => {
      const newFile: UploadedFile = {
        id: `${type}-${Date.now()}-${Math.random()}`,
        name: file.name,
        size: file.size,
        type,
        status: 'processing',
        progress: 0,
      };

      setUploadedFiles((prev) => [...prev, newFile]);

      const reader = new FileReader();
      reader.onload = (e) => {
        try {
          const content = e.target?.result as string;
          let data: TenderData | CompanyData;

          try {
            data = JSON.parse(content);
          } catch {
            if (type === 'tender') {
              data = {
                basic_info: {
                  tender_name: file.name.replace(/\.(json|pdf|docx)$/i, ''),
                },
                financial_conditions: {
                  initial_maximum_price: 5000000,
                },
              } as TenderData;
            } else {
              data = {
                company_name: file.name.replace(/\.(json|pdf|docx)$/i, ''),
                financial_info: {
                  annual_revenue: 100000000,
                },
                experience: {
                  years_in_business: 5,
                },
              } as CompanyData;
            }
          }

          setUploadedFiles((prev) =>
            prev.map((f) =>
              f.id === newFile.id
                ? { ...f, status: 'completed', progress: 100, data }
                : f
            )
          );

          if (type === 'tender') {
            setSelectedTender(newFile.id);
          } else {
            setSelectedCompany(newFile.id);
          }
        } catch (err) {
          console.error('Ошибка обработки файла:', err);
          setUploadedFiles((prev) =>
            prev.map((f) =>
              f.id === newFile.id
                ? { ...f, status: 'error', error: 'Ошибка обработки файла' }
                : f
            )
          );
        }
      };

      reader.readAsText(file);
    });
  };

  // Выбор тендера
  const handleSelectTender = (id: string) => {
    console.log('Выбран тендер:', id);
    setSelectedTender(id);
  };

  // Выбор компании
  const handleSelectCompany = (id: string) => {
    console.log('Выбрана компания:', id);
    setSelectedCompany(id);
  };

  // Удаление файла
  const handleDeleteFile = (id: string) => {
    setUploadedFiles((prev) => prev.filter((f) => f.id !== id));
    if (selectedTender === id) setSelectedTender(null);
    if (selectedCompany === id) setSelectedCompany(null);
  };

  // Запуск анализа
  const handleAnalyze = async () => {
    if (!selectedTender || !selectedCompany) {
      alert('Выберите файлы тендера и компании');
      return;
    }

    const tenderFile = uploadedFiles.find((f) => f.id === selectedTender);
    const companyFile = uploadedFiles.find((f) => f.id === selectedCompany);

    if (!tenderFile || !companyFile) {
      alert('Файлы не найдены');
      return;
    }

    if (!tenderFile.data || !companyFile.data) {
      alert('Данные файлов не загружены');
      return;
    }

    try {
      await analyze(tenderFile, companyFile);
      alert('Анализ завершён!');
      // Автоматически переключаемся на историю
      setActiveTab('history');
    } catch (err) {
      console.error('Ошибка анализа:', err);
      alert(`Ошибка: ${err instanceof Error ? err.message : 'Неизвестная ошибка'}`);
    }
  };

  // Просмотр результата
  const handleViewResult = (result: AnalysisResult) => {
    setSelectedResult(result);
    setShowResultModal(true);
  };

  // Удаление результата
  const handleDeleteResult = (id: string) => {
    if (confirm('Удалить результат анализа?')) {
      removeResult(id);
      if (selectedResult?.id === id) {
        setSelectedResult(null);
        setShowResultModal(false);
      }
    }
  };

  // Drag & Drop
  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
  };

  const handleDrop = (e: React.DragEvent, type: 'tender' | 'company') => {
    e.preventDefault();
    if (e.dataTransfer.files.length > 0) {
      handleFileUpload(e.dataTransfer.files, type);
    }
  };

  // Классы стилей
  const isDark = darkMode;
  const bgClass = isDark ? 'bg-gray-900' : 'bg-gray-50';
  const cardClass = isDark ? 'bg-gray-800 border-gray-700' : 'bg-white border-gray-200';
  const textClass = isDark ? 'text-gray-100' : 'text-gray-900';
  const mutedClass = isDark ? 'text-gray-400' : 'text-gray-600';
  const hoverClass = isDark ? 'hover:bg-gray-700' : 'hover:bg-gray-100';

  return (
    <div className={`${bgClass} min-h-screen`}>
      {/* Шапка */}
      <Header
        darkMode={darkMode}
        setDarkMode={setDarkMode}
        mobileMenuOpen={mobileMenuOpen}
        setMobileMenuOpen={setMobileMenuOpen}
        isDark={isDark}
        textClass={textClass}
        mutedClass={mutedClass}
        hoverClass={hoverClass}
      />

      <div className="max-w-7xl mx-auto px-4 py-8">
        {/* Табы */}
        <div className="flex gap-2 mb-8">
          <button
            onClick={() => setActiveTab('upload')}
            className={`flex items-center gap-2 px-6 py-3 rounded-lg font-semibold transition ${
              activeTab === 'upload'
                ? 'bg-blue-600 text-white'
                : `${cardClass} ${textClass} ${hoverClass}`
            }`}
          >
            <FileUp size={20} />
            Загрузка и анализ
          </button>
          <button
            onClick={() => setActiveTab('history')}
            className={`flex items-center gap-2 px-6 py-3 rounded-lg font-semibold transition ${
              activeTab === 'history'
                ? 'bg-blue-600 text-white'
                : `${cardClass} ${textClass} ${hoverClass}`
            }`}
          >
            <History size={20} />
            История
            {analysisResults.length > 0 && (
              <span className="bg-blue-500 text-white text-xs px-2 py-1 rounded-full">
                {analysisResults.length}
              </span>
            )}
          </button>
        </div>

        {/* Отображение ошибок */}
        {error && (
          <div className="bg-red-500/10 border border-red-500 text-red-500 px-4 py-3 rounded-lg mb-6">
            <p className="font-semibold">Ошибка анализа</p>
            <p className="text-sm">{error}</p>
          </div>
        )}

        {/* Контент табов */}
        {activeTab === 'upload' && (
          <UploadTab
            stats={stats}
            uploadedFiles={uploadedFiles}
            selectedTender={selectedTender}
            selectedCompany={selectedCompany}
            isAnalyzing={isAnalyzing}
            onFileUpload={handleFileUpload}
            onSelectTender={handleSelectTender}
            onSelectCompany={handleSelectCompany}
            onDeleteFile={handleDeleteFile}
            onAnalyze={handleAnalyze}
            onDragOver={handleDragOver}
            onDrop={handleDrop}
            cardClass={cardClass}
            textClass={textClass}
            mutedClass={mutedClass}
            hoverClass={hoverClass}
          />
        )}

        {activeTab === 'history' && (
          <HistoryTab
            analysisResults={analysisResults}
            onDeleteResult={handleDeleteResult}
            onViewResult={handleViewResult}
            cardClass={cardClass}
            textClass={textClass}
            mutedClass={mutedClass}
            hoverClass={hoverClass}
          />
        )}
      </div>

      {/* Модальное окно для просмотра результата */}
      {showResultModal && selectedResult && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <div className={`${cardClass} rounded-2xl max-w-4xl w-full max-h-[90vh] overflow-y-auto`}>
            {/* Заголовок модального окна */}
            <div className="sticky top-0 bg-inherit border-b border-gray-700 p-6 flex items-center justify-between">
              <div>
                <h2 className={`text-2xl font-bold ${textClass}`}>
                  {selectedResult.tenderName}
                </h2>
                <p className={`text-sm ${mutedClass} mt-1`}>
                  Компания: {selectedResult.companyName}
                </p>
              </div>
              <div className="flex items-center gap-4">
                <div
                  className={`px-4 py-2 rounded-full text-lg font-bold ${
                    selectedResult.matchPercentage >= 80
                      ? 'bg-green-100 text-green-700'
                      : selectedResult.matchPercentage >= 50
                      ? 'bg-yellow-100 text-yellow-700'
                      : 'bg-red-100 text-red-700'
                  }`}
                >
                  {selectedResult.matchPercentage}%
                </div>
                <button
                  onClick={() => setShowResultModal(false)}
                  className={`${hoverClass} px-4 py-2 rounded-lg transition`}
                >
                  Закрыть
                </button>
              </div>
            </div>

            {/* Содержимое */}
            <div className="p-6 space-y-6">
              {/* Требования */}
              {selectedResult.requirements && selectedResult.requirements.length > 0 && (
                <RequirementsList
                  requirements={selectedResult.requirements}
                  textClass={textClass}
                  mutedClass={mutedClass}
                  isDark={isDark}
                />
              )}

              {/* Анализ */}
              {selectedResult.analysis && (
                <div>
                  <h4 className={`text-lg font-bold ${textClass} mb-4`}>Детальный анализ</h4>
                  <div className={`${isDark ? 'bg-gray-700' : 'bg-gray-100'} p-4 rounded-lg`}>
                    <p className={`${textClass} whitespace-pre-wrap`}>
                      {selectedResult.analysis}
                    </p>
                  </div>
                </div>
              )}

              {/* Рекомендации (если есть) */}
              {selectedResult.recommendations && selectedResult.recommendations.length > 0 && (
                <RecommendationsList
                  recommendations={selectedResult.recommendations}
                  textClass={textClass}
                  mutedClass={mutedClass}
                  isDark={isDark}
                />
              )}

              {/* Информация о времени */}
              <div className="text-center pt-4 border-t border-gray-700">
                <p className={`text-sm ${mutedClass}`}>
                  Анализ проведён:{' '}
                  {new Date(selectedResult.timestamp).toLocaleString('ru-RU', {
                    day: '2-digit',
                    month: '2-digit',
                    year: 'numeric',
                    hour: '2-digit',
                    minute: '2-digit',
                  })}
                </p>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default AI;
