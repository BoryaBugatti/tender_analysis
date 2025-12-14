// useAnalysis.ts
import { useState, useCallback, useEffect } from 'react';
import type { 
  AnalysisResult, 
  UploadedFile, 
  TenderData, 
  CompanyData,
  TenderRequirements,
  CompanyProfile,
  ApiAnalysisResult 
} from './types';
import { 
  convertTenderDataToRequirements, 
  convertCompanyDataToProfile,
  convertApiResultToAnalysisResult 
} from './types';
import tenderApi from './api';

const STORAGE_KEY = 'tender_analysis_results';

export const useAnalysis = () => {
  const [analysisResults, setAnalysisResults] = useState<AnalysisResult[]>(() => {
    try {
      const stored = localStorage.getItem(STORAGE_KEY);
      return stored ? JSON.parse(stored) : [];
    } catch {
      return [];
    }
  });

  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(analysisResults));
    } catch (err) {
      console.error('Failed to save to localStorage:', err);
    }
  }, [analysisResults]);

  const analyze = useCallback(
    async (tenderFile: UploadedFile, companyFile: UploadedFile): Promise<AnalysisResult> => {
      if (!tenderFile.data || !companyFile.data) {
        throw new Error('Данные файлов не загружены');
      }

      setIsAnalyzing(true);
      setError(null);

      try {
        const tenderRequirements: TenderRequirements = convertTenderDataToRequirements(
          tenderFile.data as TenderData
        );
        
        const companyProfile: CompanyProfile = convertCompanyDataToProfile(
          companyFile.data as CompanyData
        );

        console.log('Отправка запроса к API:', { tenderRequirements, companyProfile });

        const apiResult: ApiAnalysisResult = await tenderApi.analyzeMatch(
          tenderRequirements,
          companyProfile
        );

        console.log('Получен ответ от API:', apiResult);

        const tenderName = tenderFile.name.replace(/\.(pdf|docx|xlsx|txt|json)$/i, '');
        const companyName = companyFile.name.replace(/\.(pdf|docx|xlsx|txt|json)$/i, '');

        const analysisResult: AnalysisResult = convertApiResultToAnalysisResult(
          apiResult,
          tenderName,
          companyName
        );

        setAnalysisResults((prev) => [analysisResult, ...prev].slice(0, 50));
        
        return analysisResult;
      } catch (err) {
        const errorMessage = err instanceof Error ? err.message : 'Неизвестная ошибка при анализе';
        console.error('Ошибка анализа:', err);
        setError(errorMessage);
        throw new Error(errorMessage);
      } finally {
        setIsAnalyzing(false);
      }
    },
    []
  );

  const clearResults = useCallback(() => {
    setAnalysisResults([]);
    setError(null);
    localStorage.removeItem(STORAGE_KEY);
  }, []);

  const removeResult = useCallback((id: string) => {
    setAnalysisResults((prev) => prev.filter((result) => result.id !== id));
  }, []);

  const getResultById = useCallback(
    (id: string) => {
      return analysisResults.find((result) => result.id === id);
    },
    [analysisResults]
  );

  const stats = {
    totalAnalyses: analysisResults.length,
    avgMatch: analysisResults.length > 0
      ? Math.round(
          analysisResults.reduce((sum, r) => sum + r.matchPercentage, 0) / analysisResults.length
        )
      : 0,
    highRiskCount: analysisResults.reduce(
      (count, r) => count + r.risks.filter((risk) => risk.level === 'high').length,
      0
    ),
  };

  return {
    analysisResults,
    isAnalyzing,
    error,
    analyze,
    clearResults,
    removeResult,
    getResultById,
    stats,
  };
};

export default useAnalysis;