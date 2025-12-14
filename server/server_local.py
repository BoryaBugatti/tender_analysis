# server_local.py - ЛОКАЛЬНАЯ МОДЕЛЬ С ВАЛИДАЦИЕЙ
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, validator
from typing import List, Dict, Any, Optional
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
import re
import json
from pathlib import Path

app = FastAPI(title="Tender Analysis API (Local)")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


MODEL_PATH = "../rugpt2_sft_model"

if not Path(MODEL_PATH).exists():
    raise RuntimeError(f"❌ Модель не найдена в {MODEL_PATH}")

print(f"\n{'='*70}")
print(f"🚀 Загрузка модели из {MODEL_PATH}...")
print(f"{'='*70}")

try:
    tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_PATH,
        torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
        low_cpu_mem_usage=True
    )

    if torch.cuda.is_available():
        model = model.to("cuda")
        print(f"✅ Модель на GPU: {torch.cuda.get_device_name(0)}")
    else:
        print("✅ Модель на CPU")
        
except Exception as e:
    print(f"❌ Ошибка загрузки: {e}")
    raise

PCT_RE = re.compile(r"Процент соответствия:\s*(\d{1,3})\s*%", re.IGNORECASE)

# ============ МОДЕЛИ ДАННЫХ С ВАЛИДАЦИЕЙ ============

class TenderRequirements(BaseModel):
    title: str
    budget_rub: float
    region: str
    required_licenses: List[str] = Field(default_factory=list)
    required_certs: List[str] = Field(default_factory=list)
    min_years: int = 0
    min_projects: int = 0
    special_requirements: List[str] = Field(default_factory=list)

    @validator('title')
    def title_not_empty(cls, v):
        if not v or v.strip() == "":
            raise ValueError('Название тендера не может быть пустым')
        if len(v) < 3:
            raise ValueError('Название тендера слишком короткое')
        return v.strip()

    @validator('budget_rub')
    def budget_positive(cls, v):
        if v <= 0:
            raise ValueError('Бюджет должен быть положительным числом')
        if v > 1_000_000_000_000:  # 1 триллион
            raise ValueError('Бюджет слишком большой (проверьте единицы измерения)')
        return v

    @validator('region')
    def region_not_empty(cls, v):
        if not v or v.strip() == "":
            raise ValueError('Регион не может быть пустым')
        return v.strip()


class CompanyData(BaseModel):
    name: str
    region: str
    years: int
    projects: int
    gov_exp: bool
    licenses: List[str] = Field(default_factory=list)
    certs: List[str] = Field(default_factory=list)
    revenue_mln: float = 0
    available_budget_rub: float
    can_24_7: bool = False
    warranty_months: int = 0
    has_service_center: bool = False
    engineers: int = 0
    has_branches: bool = False
    has_warehouse: bool = False

    @validator('name')
    def name_not_empty(cls, v):
        if not v or v.strip() == "":
            raise ValueError('Название компании не может быть пустым')
        if len(v) < 2:
            raise ValueError('Название компании слишком короткое')
        return v.strip()

    @validator('years')
    def years_valid(cls, v):
        if v < 0:
            raise ValueError('Опыт не может быть отрицательным')
        if v > 200:
            raise ValueError('Опыт не может превышать 200 лет')
        return v

    @validator('available_budget_rub')
    def budget_valid(cls, v):
        if v < 0:
            raise ValueError('Бюджет не может быть отрицательным')
        return v


class AnalysisRequest(BaseModel):
    tender: TenderRequirements
    company: CompanyData


class AnalysisResponse(BaseModel):
    pct: int
    analysis: str
    blocks: Dict[str, str] = Field(default_factory=dict)


class ValidationResponse(BaseModel):
    valid: bool
    document_type: Optional[str] = None
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    suggestions: List[str] = Field(default_factory=list)


# ============ ФУНКЦИИ ВАЛИДАЦИИ ============

def validate_json_structure(data: Any) -> tuple[bool, str]:
    """Базовая проверка JSON структуры"""
    if not isinstance(data, dict):
        return False, "Документ должен быть JSON объектом (не массивом, не строкой)"
    
    if not data:
        return False, "Документ пустой"
    
    if len(data) < 2:
        return False, "Документ содержит слишком мало полей"
    
    return True, ""


def auto_detect_document_type(data: Dict[str, Any]) -> str:
    """Автоматическое определение типа документа"""
    tender_score = 0
    company_score = 0
    
    # Ключевые слова тендера
    tender_keywords = [
        'tender', 'purchase', 'lot', 'nmck', 'procurement', 
        'тендер', 'закупка', 'лот', 'нмцк', 'предмет закупки'
    ]
    
    # Ключевые слова компании
    company_keywords = [
        'company', 'inn', 'kpp', 'ogrn', 'employee', 'staff',
        'компания', 'инн', 'кпп', 'огрн', 'сотрудник', 'персонал'
    ]
    
    data_str = json.dumps(data, ensure_ascii=False).lower()
    
    for keyword in tender_keywords:
        if keyword in data_str:
            tender_score += 1
    
    for keyword in company_keywords:
        if keyword in data_str:
            company_score += 1
    
    if tender_score > company_score:
        return "tender"
    elif company_score > tender_score:
        return "company"
    else:
        return "unknown"


def validate_tender_document(data: Dict[str, Any]) -> ValidationResponse:
    """Валидация документа тендера"""
    errors = []
    warnings = []
    suggestions = []
    
    # Проверка базовой структуры
    is_valid_json, json_error = validate_json_structure(data)
    if not is_valid_json:
        return ValidationResponse(
            valid=False,
            document_type=None,
            errors=[json_error]
        )
    
    # Алиасы полей для гибкости
    field_map = {
        'title': ['title', 'tender_name', 'name', 'subject', 'tender_title', 'object'],
        'budget_rub': ['budget_rub', 'budget', 'initial_maximum_price', 'price', 'nmck', 'cost'],
        'region': ['region', 'location', 'address', 'city', 'region_name']
    }
    
    # Поиск полей
    found_fields = {}
    for field, aliases in field_map.items():
        for alias in aliases:
            for key in data.keys():
                if alias in key.lower():
                    found_fields[field] = data[key]
                    break
            if field in found_fields:
                break
    
    # Проверка обязательных полей
    required = ['title', 'budget_rub', 'region']
    for field in required:
        if field not in found_fields:
            errors.append(f"Отсутствует обязательное поле: {field}")
    
    # Проверка на признаки компании
    company_indicators = ['inn', 'kpp', 'ogrn', 'years_in_business', 'employee']
    if any(ind in str(data).lower() for ind in company_indicators):
        warnings.append("⚠️ Документ содержит поля, характерные для компании")
        suggestions.append("Убедитесь, что загружен правильный документ тендера")
    
    # Проверка типов данных
    if 'budget_rub' in found_fields:
        try:
            budget = float(found_fields['budget_rub'])
            if budget <= 0:
                errors.append("Бюджет должен быть положительным")
        except (ValueError, TypeError):
            errors.append("Бюджет должен быть числом")
    
    is_valid = len(errors) == 0
    
    return ValidationResponse(
        valid=is_valid,
        document_type="tender" if is_valid else None,
        errors=errors,
        warnings=warnings,
        suggestions=suggestions
    )


def validate_company_document(data: Dict[str, Any]) -> ValidationResponse:
    """Валидация документа компании"""
    errors = []
    warnings = []
    suggestions = []
    
    # Проверка базовой структуры
    is_valid_json, json_error = validate_json_structure(data)
    if not is_valid_json:
        return ValidationResponse(
            valid=False,
            document_type=None,
            errors=[json_error]
        )
    
    # Алиасы полей
    field_map = {
        'name': ['name', 'company_name', 'title', 'organization', 'firm'],
        'region': ['region', 'location', 'address', 'city'],
        'years': ['years', 'years_in_business', 'experience', 'work_experience', 'age'],
        'available_budget_rub': ['available_budget_rub', 'budget', 'capital', 'revenue', 'funds']
    }
    
    # Поиск полей
    found_fields = {}
    for field, aliases in field_map.items():
        for alias in aliases:
            for key in data.keys():
                if alias in key.lower():
                    found_fields[field] = data[key]
                    break
            if field in found_fields:
                break
    
    # Проверка обязательных полей
    required = ['name', 'region', 'years', 'available_budget_rub']
    for field in required:
        if field not in found_fields:
            errors.append(f"Отсутствует обязательное поле: {field}")
    
    # Проверка на признаки тендера
    tender_indicators = ['tender_name', 'tender_number', 'lot', 'nmck', 'purchase']
    if any(ind in str(data).lower() for ind in tender_indicators):
        warnings.append("⚠️ Документ содержит поля, характерные для тендера")
        suggestions.append("Убедитесь, что загружен правильный документ компании")
    
    # Проверка типов данных
    if 'years' in found_fields:
        try:
            years = int(found_fields['years'])
            if years < 0:
                errors.append("Опыт не может быть отрицательным")
            if years > 200:
                errors.append("Опыт не может превышать 200 лет")
        except (ValueError, TypeError):
            errors.append("Опыт должен быть целым числом")
    
    if 'available_budget_rub' in found_fields:
        try:
            budget = float(found_fields['available_budget_rub'])
            if budget < 0:
                errors.append("Бюджет не может быть отрицательным")
        except (ValueError, TypeError):
            errors.append("Бюджет должен быть числом")
    
    is_valid = len(errors) == 0
    
    return ValidationResponse(
        valid=is_valid,
        document_type="company" if is_valid else None,
        errors=errors,
        warnings=warnings,
        suggestions=suggestions
    )


# ============ ЭНДПОИНТЫ ============

@app.get("/")
async def root():
    return {
        "service": "Tender Analysis API (Local)",
        "status": "running",
        "model_path": MODEL_PATH,
        "device": "cuda" if torch.cuda.is_available() else "cpu",
        "endpoints": {
            "/api/validate-document": "POST - Валидация документа",
            "/api/analyze": "POST - Анализ тендера",
            "/health": "GET - Проверка здоровья"
        }
    }


@app.post("/api/validate-document", response_model=ValidationResponse)
async def validate_document(document: Dict[str, Any], expected_type: str):
    """
    Валидация загруженного документа
    expected_type: "tender" или "company"
    """
    print(f"\n{'='*70}")
    print(f"📋 Валидация документа (ожидается: {expected_type})")
    
    # Автоопределение типа
    detected_type = auto_detect_document_type(document)
    print(f"🔍 Определён тип: {detected_type}")
    
    # Валидация
    if expected_type == "tender":
        result = validate_tender_document(document)
        if detected_type == "company":
            result.warnings.append("Документ больше похож на данные компании")
    elif expected_type == "company":
        result = validate_company_document(document)
        if detected_type == "tender":
            result.warnings.append("Документ больше похож на тендер")
    else:
        return ValidationResponse(
            valid=False,
            document_type=None,
            errors=[f"Неизвестный тип документа: {expected_type}"]
        )
    
    status = "✅ Валидация успешна" if result.valid else "❌ Валидация провалена"
    print(f"{status}")
    if result.errors:
        print(f"Ошибки: {', '.join(result.errors)}")
    print(f"{'='*70}\n")
    
    return result


@app.post("/api/analyze", response_model=AnalysisResponse)
async def analyze_tender(request: AnalysisRequest):
    print(f"\n{'='*70}")
    print(f"📥 Анализ: {request.tender.title}")
    print(f"   Компания: {request.company.name}")
    
    try:
        prompt = build_prompt(request.tender, request.company)
        
        # Токенизация
        inputs = tokenizer(prompt, return_tensors="pt", truncation=True, max_length=1024)
        
        if torch.cuda.is_available():
            inputs = {k: v.to("cuda") for k, v in inputs.items()}
        
        print(f"🤖 Генерация...")
        
        # Генерация
        with torch.no_grad():
            outputs = model.generate(
                **inputs,
                max_new_tokens=512,
                temperature=0.7,
                top_p=0.9,
                do_sample=True,
                pad_token_id=tokenizer.pad_token_id or tokenizer.eos_token_id,
                repetition_penalty=1.1
            )
        
        # Декодирование
        full_text = tokenizer.decode(outputs[0], skip_special_tokens=True)
        
        # Извлечение ответа
        if "### ОТВЕТ" in full_text:
            generated_text = full_text.split("### ОТВЕТ")[-1].strip()
        else:
            generated_text = full_text[len(prompt):].strip()
        
        print(f"✅ Сгенерировано {len(generated_text)} символов")
        
        # Парсинг
        parsed = parse_model_output(generated_text)
        
        print(f"📊 Процент: {parsed['pct']}%")
        print(f"{'='*70}\n")
        
        return AnalysisResponse(
            pct=parsed["pct"],
            analysis=parsed["analysis"],
            blocks=parsed["blocks"]
        )
        
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "model": MODEL_PATH,
        "model_loaded": model is not None,
        "cuda": torch.cuda.is_available(),
        "gpu_name": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None
    }


def build_prompt(tender: TenderRequirements, company: CompanyData) -> str:
    licenses_str = ", ".join(tender.required_licenses) if tender.required_licenses else "не указаны"
    certs_str = ", ".join(tender.required_certs) if tender.required_certs else "не указаны"
    special_str = ", ".join(tender.special_requirements) if tender.special_requirements else "нет"
    
    company_licenses_str = ", ".join(company.licenses) if company.licenses else "нет"
    company_certs_str = ", ".join(company.certs) if company.certs else "нет"
    
    prompt = f"""### ЗАДАНИЕ
Оцени соответствие компании требованиям тендера. Дай разбор по блокам и итоговый процент.

### ТРЕБОВАНИЯ ТЕНДЕРА
Предмет: {tender.title}
НМЦК: {int(tender.budget_rub)} руб.
Регион: {tender.region}
Требуемые лицензии: {licenses_str}
Требуемые сертификаты: {certs_str}
Мин. опыт: {tender.min_years} лет
Мин. проектов: {tender.min_projects}
Спец. требования: {special_str}

### ДАННЫЕ КОМПАНИИ
Название: {company.name}
Регион: {company.region}
Опыт: {company.years} лет
Проектов: {company.projects}
Опыт гос. контрактов: {"Да" if company.gov_exp else "Нет"}
Лицензии: {company_licenses_str}
Сертификаты: {company_certs_str}
Доступный бюджет: {int(company.available_budget_rub)} руб.
24/7: {"Да" if company.can_24_7 else "Нет"}
Гарантия: {company.warranty_months} мес.

### ОТВЕТ
"""
    return prompt


def parse_model_output(text: str) -> Dict[str, Any]:
    pct_match = PCT_RE.search(text)
    pct = int(pct_match.group(1)) if pct_match else 50
    
    blocks = {}
    lines = text.split("\n")
    current_block = None
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
            
        if any(keyword in line for keyword in ["Лицензии", "Сертификаты", "Опыт:", "Проекты:", 
                                                  "Финансы:", "Спец. требования:", "Регион:"]):
            parts = line.split(":", 1)
            if len(parts) == 2:
                current_block = parts[0].strip()
                blocks[current_block] = parts[1].strip()
        elif current_block and line:
            blocks[current_block] = blocks.get(current_block, "") + " " + line
    
    return {"pct": pct, "analysis": text, "blocks": blocks}


if __name__ == "__main__":
    import uvicorn
    print(f"\n{'='*70}")
    print(f"🚀 TenderAI Local API запущен")
    print(f"📡 http://localhost:8000")
    print(f"📚 Документация: http://localhost:8000/docs")
    print(f"🎯 Модель: {MODEL_PATH}")
    print(f"{'='*70}\n")
    uvicorn.run(app, host="0.0.0.0", port=8000)
