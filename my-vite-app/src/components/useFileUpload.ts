// src/hooks/useFileUpload.ts

import { useState, useCallback } from 'react';
import type { UploadedFile, TenderData, CompanyData } from './types';

export const useFileUpload = () => {
  const [uploadedFiles, setUploadedFiles] = useState<UploadedFile[]>([]);

  const readFileAsText = (file: File): Promise<string> => {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = (e) => resolve(e.target?.result as string);
      reader.onerror = (e) => reject(e);
      reader.readAsText(file);
    });
  };

  const handleFileUpload = useCallback(
    async (files: FileList, type: 'tender' | 'company') => {
      const filesArray = Array.from(files);

      for (const file of filesArray) {
        const fileId = `${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;

        const newFile: UploadedFile = {
          id: fileId,
          name: file.name,
          size: file.size,
          type,
          status: 'uploading',
          progress: 0,
        };

        setUploadedFiles((prev) => [...prev, newFile]);

        try {
          const fileContent = await readFileAsText(file);
          let parsedData: TenderData | CompanyData;

          try {
            parsedData = JSON.parse(fileContent);
          } catch (e) {
            throw new Error('Невозможно распарсить JSON файл');
          }

          // Симулируем прогресс
          for (let i = 0; i <= 100; i += 20) {
            await new Promise((resolve) => setTimeout(resolve, 200));
            setUploadedFiles((prev) =>
              prev.map((f) => (f.id === fileId ? { ...f, progress: i } : f))
            );
          }

          setUploadedFiles((prev) =>
            prev.map((f) =>
              f.id === fileId
                ? { ...f, status: 'completed', progress: 100, data: parsedData }
                : f
            )
          );
        } catch (error) {
          console.error('Ошибка загрузки файла:', error);
          setUploadedFiles((prev) =>
            prev.map((f) =>
              f.id === fileId
                ? {
                    ...f,
                    status: 'error',
                    error:
                      error instanceof Error ? error.message : 'Неизвестная ошибка',
                  }
                : f
            )
          );
        }
      }
    },
    []
  );

  const deleteFile = useCallback((fileId: string) => {
    setUploadedFiles((prev) => prev.filter((f) => f.id !== fileId));
  }, []);

  return {
    uploadedFiles,
    handleFileUpload,
    deleteFile,
  };
};
