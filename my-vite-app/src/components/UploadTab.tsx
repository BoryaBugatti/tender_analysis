import React from 'react';
import { RefreshCw, ArrowRight } from 'lucide-react';
import StatsCards from './StatsCards';
import FileUploadZone from './FileUploadZone';
import FileList from './FileList';
import type { UploadedFile, Stats } from "./types";

interface UploadTabProps {
  stats: Stats;
  uploadedFiles: UploadedFile[];
  selectedTender: string | null;
  selectedCompany: string | null;
  isAnalyzing: boolean;
  onFileUpload: (files: FileList, type: 'tender' | 'company') => void;
  onSelectTender: (id: string) => void;
  onSelectCompany: (id: string) => void;
  onDeleteFile: (id: string) => void;
  onAnalyze: () => void;
  onDragOver: (e: React.DragEvent) => void;
  onDrop: (e: React.DragEvent, type: 'tender' | 'company') => void;
  cardClass: string;
  textClass: string;
  mutedClass: string;
  hoverClass: string;
}

const UploadTab: React.FC<UploadTabProps> = ({
  stats,
  uploadedFiles,
  selectedTender,
  selectedCompany,
  isAnalyzing,
  onFileUpload,
  onSelectTender,
  onSelectCompany,
  onDeleteFile,
  onAnalyze,
  onDragOver,
  onDrop,
  cardClass,
  textClass,
  mutedClass,
  hoverClass,
}) => {
  const tenderFiles = uploadedFiles.filter((f) => f.type === 'tender');
  const companyFiles = uploadedFiles.filter((f) => f.type === 'company');

  return (
    <div className="space-y-8">
      {/* Stats */}
      <StatsCards
        stats={stats}
        cardClass={cardClass}
        mutedClass={mutedClass}
        textClass={textClass}
      />

      {/* Upload Zones */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Tender Upload */}
        <div>
          <FileUploadZone
            type="tender"
            onFileUpload={onFileUpload}
            onDragOver={onDragOver}
            onDrop={onDrop}
            cardClass={cardClass}
            hoverClass={hoverClass}
            textClass={textClass}
            mutedClass={mutedClass}
          />
          <FileList
            files={tenderFiles}
            selectedFileId={selectedTender}
            onSelectFile={onSelectTender}
            onDeleteFile={onDeleteFile}
            cardClass={cardClass}
            textClass={textClass}
            mutedClass={mutedClass}
            hoverClass={hoverClass}
          />
        </div>

        {/* Company Upload */}
        <div>
          <FileUploadZone
            type="company"
            onFileUpload={onFileUpload}
            onDragOver={onDragOver}
            onDrop={onDrop}
            cardClass={cardClass}
            hoverClass={hoverClass}
            textClass={textClass}
            mutedClass={mutedClass}
          />
          <FileList
            files={companyFiles}
            selectedFileId={selectedCompany}
            onSelectFile={onSelectCompany}
            onDeleteFile={onDeleteFile}
            cardClass={cardClass}
            textClass={textClass}
            mutedClass={mutedClass}
            hoverClass={hoverClass}
          />
        </div>
      </div>

      {/* Analyze Button */}
      <div className="flex justify-center">
        <button
          onClick={onAnalyze}
          disabled={!selectedTender || !selectedCompany || isAnalyzing}
          className={`px-8 py-4 rounded-xl font-semibold text-white transition-all ${
            !selectedTender || !selectedCompany || isAnalyzing
              ? 'bg-gray-400 cursor-not-allowed'
              : 'bg-blue-600 hover:bg-blue-700 shadow-lg hover:shadow-xl'
          }`}
        >
          {isAnalyzing ? (
            <div className="flex items-center space-x-2">
              <RefreshCw className="animate-spin" size={20} />
              <span>Анализируем...</span>
            </div>
          ) : (
            <div className="flex items-center space-x-2">
              <span>Провести анализ</span>
              <ArrowRight size={20} />
            </div>
          )}
        </button>
      </div>
    </div>
  );
};

export default UploadTab;
