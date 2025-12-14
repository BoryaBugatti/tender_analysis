import React from 'react';
import { Upload } from 'lucide-react';

interface FileUploadZoneProps {
  type: 'tender' | 'company';
  onFileUpload: (files: FileList, type: 'tender' | 'company') => void;
  onDragOver: (e: React.DragEvent) => void;
  onDrop: (e: React.DragEvent, type: 'tender' | 'company') => void;
  cardClass: string;
  hoverClass: string;
  textClass: string;
  mutedClass: string;
}

const FileUploadZone: React.FC<FileUploadZoneProps> = ({
  type,
  onFileUpload,
  onDragOver,
  onDrop,
  cardClass,
  hoverClass,
  textClass,
  mutedClass,
}) => {
  const handleClick = () => {
    const input = document.createElement('input');
    input.type = 'file';
    input.accept = '.json';
    input.onchange = (e) => {
      const files = (e.target as HTMLInputElement).files;
      if (files) onFileUpload(files, type);
    };
    input.click();
  };

  return (
    <div>
      <h2 className={`text-lg font-semibold ${textClass} mb-4`}>
        {type === 'tender' ? 'Загрузить тендер' : 'Загрузить компанию'}
      </h2>
      <div
        onDragOver={onDragOver}
        onDrop={(e) => onDrop(e, type)}
        onClick={handleClick}
        className={`${cardClass} border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-colors ${hoverClass}`}
      >
        <Upload className={`mx-auto ${mutedClass}`} size={48} />
        <p className={`${textClass} font-medium mt-4`}>
          Перетащите файл {type === 'tender' ? 'тендера' : 'компании'} или нажмите
        </p>
        <p className={`${mutedClass} text-sm mt-2`}>
          JSON файлы (
          {type === 'tender'
            ? 'tender_*.json, data*_filled.json'
            : 'company*_filled.json'}
          )
        </p>
      </div>
    </div>
  );
};

export default FileUploadZone;
