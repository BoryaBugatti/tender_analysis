from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Dict, Any
import requests
import os
import re
from dotenv import load_dotenv
import json

load_dotenv()

app = FastAPI(title="Tender Analysis API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

HF_API_URL = "https://router.huggingface.co/models/BoryaBugatti/rugpt2-tender-analysis"

HF_TOKEN = os.getenv("HF_TOKEN", "")

PCT_RE = re.compile(r"Процент соответствия:\s*(\d{1,3})\s*%", re.IGNORECASE)

print(f"\n{'='*70}")
print(f"🚀 BACKEND ЗАПУЩЕН")
print(f"{'='*70}")
print(f"📡 HF API URL: {HF_API_URL}")
print(f"🔑 HF Token: {HF_TOKEN[:20]}..." if HF_TOKEN else "❌ TOKEN НЕ УСТАНОВЛЕН!")
print(f"{'='*70}\n")

class TenderRequirements(BaseModel):
    title: str
    budget_rub: float
    region: str
    required_licenses: List[str] = Field(default_factory=list)
    required_certs: List[str] = Field(default_factory=list)
    min_years: int = 0
    min_projects: int = 0
    special_requirements: List[str] = Field(default_factory=list)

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

class AnalysisRequest(BaseModel):
    tender: TenderRequirements
    company: CompanyData

class AnalysisResponse(BaseModel):
    pct: int
    analysis: str
    blocks: Dict[str, str] = Field(default_factory=dict)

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

def query_huggingface(prompt: str, max_new_tokens: int = 512) -> str:
    """Запрос к Hugging Face через requests"""
    
    if not HF_TOKEN:
        raise HTTPException(
            status_code=500,
            detail="HF_TOKEN не установлен! Добавьте токен в .env файл"
        )
    
    headers = {
        "Authorization": f"Bearer {HF_TOKEN}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "inputs": prompt,
        "parameters": {
            "max_new_tokens": max_new_tokens,
            "temperature": 0.7,
            "top_p": 0.9,
            "do_sample": True,
            "return_full_text": False
        }
    }
    
    print(f"\n📤 Отправка запроса...")
    print(f"   URL: {HF_API_URL}")
    print(f"   Headers: Authorization=Bearer {HF_TOKEN[:10]}...")
    print(f"   Payload keys: {list(payload.keys())}")
    
    try:
        response = requests.post(
            HF_API_URL,
            headers=headers,
            json=payload,
            timeout=180
        )
        
        print(f"📥 Ответ получен:")
        print(f"   Status: {response.status_code}")
        print(f"   Headers: {dict(response.headers)}")
        
        if response.status_code != 200:
            print(f"❌ Ошибка: {response.text}")
            raise HTTPException(
                status_code=response.status_code,
                detail=f"HF API error: {response.text[:500]}"
            )
        
        result = response.json()
        print(f"   Response type: {type(result)}")
        
        if isinstance(result, list) and len(result) > 0:
            generated = result[0].get("generated_text", "")
            print(f"✅ Получено {len(generated)} символов")
            return generated
            
        elif isinstance(result, dict):
            if "error" in result:
                error_msg = result["error"]
                if "loading" in error_msg.lower():
                    raise HTTPException(
                        status_code=503,
                        detail="Модель загружается. Подождите 1-2 минуты."
                    )
                raise HTTPException(status_code=500, detail=f"HF: {error_msg}")
            
            if "generated_text" in result:
                return result["generated_text"]
        
        raise HTTPException(
            status_code=500,
            detail=f"Неожиданный формат: {json.dumps(result)[:200]}"
        )
        
    except requests.exceptions.Timeout:
        raise HTTPException(status_code=504, detail="Timeout")
    except requests.exceptions.RequestException as e:
        print(f"❌ Request error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Unexpected: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/")
async def root():
    return {
        "service": "Tender Analysis API",
        "status": "running",
        "model": "BoryaBugatti/rugpt2-tender-analysis",
        "hf_token_set": bool(HF_TOKEN),
        "api_url": HF_API_URL
    }

@app.post("/api/analyze", response_model=AnalysisResponse)
async def analyze_tender(request: AnalysisRequest):
    """Анализ соответствия"""
    
    print(f"\n{'='*70}")
    print(f"📥 Запрос на анализ")
    print(f"   Тендер: {request.tender.title}")
    print(f"   Компания: {request.company.name}")
    
    prompt = build_prompt(request.tender, request.company)
    
    try:
        generated_text = query_huggingface(prompt, max_new_tokens=512)
        
        if not generated_text:
            raise HTTPException(status_code=500, detail="Пустой ответ от модели")
        
        parsed = parse_model_output(generated_text)
        
        print(f"📊 Результат: {parsed['pct']}%")
        print(f"{'='*70}\n")
        
        return AnalysisResponse(
            pct=parsed["pct"],
            analysis=parsed["analysis"],
            blocks=parsed["blocks"]
        )
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "model": "BoryaBugatti/rugpt2-tender-analysis",
        "hf_token_present": bool(HF_TOKEN)
    }

@app.get("/test-hf")
async def test_hf():
    """Тестовый запрос к HF API"""
    if not HF_TOKEN:
        return {"error": "HF_TOKEN not set"}
    
    try:
        response = requests.post(
            HF_API_URL,
            headers={"Authorization": f"Bearer {HF_TOKEN}"},
            json={"inputs": "Тест"},
            timeout=30
        )
        return {
            "status_code": response.status_code,
            "response": response.json() if response.status_code == 200 else response.text
        }
    except Exception as e:
        return {"error": str(e)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
