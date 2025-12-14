// api.ts
import axios, { AxiosError } from 'axios';
import type { TenderRequirements, CompanyProfile, ApiAnalysisResult } from './types';

const API_BASE_URL ='http://localhost:8000';

interface AnalyzeRequest {
  tender: TenderRequirements;
  company: CompanyProfile;
}

interface ApiErrorResponse {
  detail: string;
}

export const tenderApi = {
  analyzeMatch: async (
    tender: TenderRequirements,
    company: CompanyProfile
  ): Promise<ApiAnalysisResult> => {
    try {
      const response = await axios.post<ApiAnalysisResult>(
        `${API_BASE_URL}/api/analyze`,
        {
          tender,
          company,
        } as AnalyzeRequest,
        {
          headers: {
            'Content-Type': 'application/json',
          },
          timeout: 60000,
        }
      );

      return response.data;
    } catch (error) {
      if (axios.isAxiosError(error)) {
        const axiosError = error as AxiosError<ApiErrorResponse>;
        
        if (axiosError.response) {
          const errorMessage = axiosError.response.data?.detail || 
                               `HTTP ${axiosError.response.status}: ${axiosError.response.statusText}`;
          console.error('Ошибка API:', errorMessage);
          throw new Error(errorMessage);
        } else if (axiosError.request) {
          console.error('Ошибка сети: backend недоступен');
          throw new Error('Backend недоступен. Убедитесь, что сервер запущен на http://localhost:8000');
        }
      }
      
      console.error('Неизвестная ошибка:', error);
      throw new Error('Произошла неизвестная ошибка при анализе');
    }
  },

  healthCheck: async (): Promise<{ status: string }> => {
    try {
      const response = await axios.get(`${API_BASE_URL}/health`, {
        timeout: 5000,
      });
      return response.data;
    } catch (error) {
      console.error('Health check failed:', error);
      throw new Error('Backend недоступен');
    }
  },

  getServiceInfo: async (): Promise<{ service: string; status: string; model: string }> => {
    try {
      const response = await axios.get(`${API_BASE_URL}/`);
      return response.data;
    } catch (error) {
      console.error('Failed to get service info:', error);
      throw error;
    }
  },
};

export default tenderApi;
