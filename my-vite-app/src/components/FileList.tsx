// components/FileList.tsx
import React from 'react';
import { FileText, Trash2, CheckCircle } from 'lucide-react';
import type { UploadedFile } from './types';

interface FileListProps {
  files: UploadedFile[];
  selectedFileId: string | null;
  onSelectFile: (id: string) => void;
  onDeleteFile: (id: string) => void;
  cardClass: string;
  textClass: string;
  mutedClass: string;
  hoverClass: string;
}

const FileList: React.FC<FileListProps> = ({
  files,
  selectedFileId,
  onSelectFile,
  onDeleteFile,
  cardClass,
  textClass,
  mutedClass,
  hoverClass,
}) => {
  if (files.length === 0) return null;

  return (
    <div className="mt-4 space-y-2">
      {files.map((file) => (
        <div
          key={file.id}
          onClick={() => file.status === 'completed' && onSelectFile(file.id)}
          className={`${cardClass} border rounded-lg p-3 ${
            file.status === 'completed' ? 'cursor-pointer' : 'cursor-default'
          } ${selectedFileId === file.id ? 'border-blue-500 bg-blue-500/10' : ''} ${
            file.status === 'completed' ? hoverClass : ''
          } transition-all`}
        >
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3 flex-1">
              <FileText className={`w-5 h-5 ${mutedClass}`} />
              <div className="flex-1 min-w-0">
                <div className={`${textClass} text-sm font-medium truncate`}>
                  {file.name}
                </div>
                <div className={`${mutedClass} text-xs`}>
                  {(file.size / 1024).toFixed(1)} KB • {file.status === 'completed' ? 'Готов' : 'Обработка...'}
                </div>
              </div>
              {selectedFileId === file.id && (
                <CheckCircle className="w-5 h-5 text-blue-500" />
              )}
            </div>
            <button
              onClick={(e) => {
                e.stopPropagation();
                onDeleteFile(file.id);
              }}
              className={`${hoverClass} p-2 rounded transition`}
            >
              <Trash2 className="w-4 h-4 text-red-400" />
            </button>
          </div>

          {/* Progress bar */}
          {file.status === 'processing' && (
            <div className="mt-2 h-1 bg-gray-600 rounded-full overflow-hidden">
              <div
                className="h-full bg-blue-500 transition-all duration-300"
                style={{ width: `${file.progress}%` }}
              />
            </div>
          )}

          {/* Error */}
          {file.status === 'error' && (
            <div className="mt-2 text-xs text-red-400">{file.error}</div>
          )}
        </div>
      ))}
    </div>
  );
};

export default FileList;
