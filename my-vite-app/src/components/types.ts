// types.ts
// ============================================
// СТАРЫЕ ТИПЫ (для существующего UI)
// ============================================

export interface TenderData {
  tender_type?: string;
  basic_info?: {
    purchase_number?: string;
    tender_number?: string;
    purchase_name?: string;
    tender_name?: string;
  };
  customer_info?: {
    name?: string;
    company_name?: string;
    inn?: string;
  };
  financial_conditions?: {
    initial_maximum_price?: number;
  };
  commercial_terms?: {
    budget_max?: string;
  };
}

export interface CompanyData {
  company_name?: string;
  inn?: string;
  financial_info?: {
    annual_revenue?: number;
  };
  experience?: {
    years_in_business?: number;
  };
}

export interface UploadedFile {
  id: string;
  name: string;
  size: number;
  type: 'tender' | 'company';
  status: 'uploading' | 'processing' | 'completed' | 'error';
  progress: number;
  data?: TenderData | CompanyData;
  error?: string;
}

export interface Requirement {
  title: string;
  type: string;
  status: 'met' | 'partial' | 'not_met';
}

export interface Risk {
  title: string;
  level: 'high' | 'medium' | 'low';
  description: string;
}

export interface AnalysisResult {
  id: string;
  tenderName: string;
  companyName: string;
  matchPercentage: number;
  analysis: string;
  requirements: Requirement[];
  risks: Risk[];
  recommendations: string[];
  timestamp: string;
}

export interface Stats {
  totalAnalyses: number;
  avgMatch: number;
  highRiskCount: number;
}

// ============================================
// НОВЫЕ ТИПЫ (для backend API)
// ============================================

export interface TenderRequirements {
  title: string;
  budget_rub: number;
  region: string;
  required_licenses: string[];
  required_certs: string[];
  min_years: number;
  min_projects: number;
  special_requirements: string[];
}

export interface CompanyProfile {
  name: string;
  region: string;
  years: number;
  projects: number;
  gov_exp: boolean;
  licenses: string[];
  certs: string[];
  revenue_mln: number;
  available_budget_rub: number;
  can_24_7: boolean;
  warranty_months: number;
  has_service_center: boolean;
  engineers: number;
  has_branches: boolean;
  has_warehouse: boolean;
}

export interface ApiAnalysisResult {
  pct: number;
  analysis: string;
  blocks: Record<string, string>;
}

// ============================================
// УТИЛИТЫ
// ============================================

export function convertTenderDataToRequirements(tender: TenderData): TenderRequirements {
  const budget = 
    tender.financial_conditions?.initial_maximum_price || 
    (tender.commercial_terms?.budget_max ? parseFloat(tender.commercial_terms.budget_max) : 0);

  return {
    title: tender.basic_info?.tender_name || tender.basic_info?.purchase_name || 'Не указано',
    budget_rub: budget,
    region: 'Москва',
    required_licenses: [],
    required_certs: [],
    min_years: 0,
    min_projects: 0,
    special_requirements: [],
  };
}

export function convertCompanyDataToProfile(company: CompanyData): CompanyProfile {
  return {
    name: company.company_name || 'Не указано',
    region: 'Москва',
    years: company.experience?.years_in_business || 0,
    projects: 0,
    gov_exp: false,
    licenses: [],
    certs: [],
    revenue_mln: (company.financial_info?.annual_revenue || 0) / 1000000,
    available_budget_rub: (company.financial_info?.annual_revenue || 0) * 0.3,
    can_24_7: false,
    warranty_months: 12,
    has_service_center: false,
    engineers: 0,
    has_branches: false,
    has_warehouse: false,
  };
}

export function convertApiResultToAnalysisResult(
  apiResult: ApiAnalysisResult,
  tenderName: string,
  companyName: string
): AnalysisResult {
  const requirements: Requirement[] = Object.entries(apiResult.blocks).map(([title, description]) => {
    const lowerDesc = description.toLowerCase();
    let status: 'met' | 'partial' | 'not_met' = 'partial';
    
    if (lowerDesc.includes('соответствует') || lowerDesc.includes('подходит')) {
      status = 'met';
    } else if (lowerDesc.includes('не соответствует') || lowerDesc.includes('отсутствует')) {
      status = 'not_met';
    }

    return {
      title,
      type: title.toLowerCase().includes('лицензи') ? 'Лицензии' : 
            title.toLowerCase().includes('сертификат') ? 'Сертификаты' : 'Прочее',
      status,
    };
  });

  const risks: Risk[] = [];
  if (apiResult.pct < 50) {
    risks.push({
      title: 'Критически низкое соответствие',
      level: 'high',
      description: 'Компания не соответствует большинству требований',
    });
  } else if (apiResult.pct < 70) {
    risks.push({
      title: 'Низкое соответствие',
      level: 'medium',
      description: 'Компания соответствует менее 70% требований',
    });
  } else if (apiResult.pct < 85) {
    risks.push({
      title: 'Частичное соответствие',
      level: 'low',
      description: 'Некоторые требования не полностью выполнены',
    });
  } else {
    risks.push({
      title: 'Риски минимальны',
      level: 'low',
      description: 'Компания хорошо соответствует требованиям',
    });
  }

  const recommendations: string[] = [
    'Подготовить документы, подтверждающие опыт',
    'Обеспечить финансовые гарантии',
    'Проверить наличие всех требуемых лицензий',
  ];

  return {
    id: `analysis_${Date.now()}`,
    tenderName,
    companyName,
    matchPercentage: apiResult.pct,
    analysis: apiResult.analysis,
    requirements,
    risks,
    recommendations,
    timestamp: new Date().toISOString(),
  };
}
