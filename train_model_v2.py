"""
Скрипт для обучения ru-GPT2 модели на анализ тендерной документации
Оптимизирован для RTX 3060 12GB
"""

import json
import os
from pathlib import Path
import torch
from torch.utils.data import Dataset, DataLoader
from transformers import (
    GPT2LMHeadModel, 
    GPT2Tokenizer,
    TrainingArguments,
    Trainer,
    DataCollatorForLanguageModeling
)
from typing import Dict, List, Tuple
import logging

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TenderCompanyDataset(Dataset):
    """
    Датасет для обучения модели на данных тендеров и компаний
    """
    def __init__(self, tokenizer, data_dir: str, companies_dir: str, max_length: int = 512):
        self.tokenizer = tokenizer
        self.max_length = max_length
        self.examples = []
        
        logger.info("Загрузка данных...")
        
        # Загружаем тендеры
        tenders = self._load_json_files(data_dir, pattern="*.json")
        logger.info(f"Загружено {len(tenders)} тендеров")
        
        # Загружаем компании
        companies = self._load_json_files(companies_dir, pattern="*.json")
        logger.info(f"Загружено {len(companies)} компаний")
        
        # Создаем обучающие примеры
        self._create_training_examples(tenders, companies)
        logger.info(f"Создано {len(self.examples)} обучающих примеров")
    
    def _load_json_files(self, directory: str, pattern: str = "*.json") -> List[Dict]:
        """Загрузка всех JSON файлов из директории"""
        data = []
        path = Path(directory)
        
        if not path.exists():
            logger.warning(f"Директория {directory} не найдена")
            return data
            
        for file_path in sorted(path.glob(pattern)):
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data.append(json.load(f))
            except Exception as e:
                logger.error(f"Ошибка загрузки {file_path}: {e}")
        
        return data
    
    def _create_training_examples(self, tenders: List[Dict], companies: List[Dict]):
        """
        Создание обучающих примеров в формате:
        <|startoftext|>
        ЗАДАЧА: Проанализировать соответствие компании тендеру
        ТЕНДЕР: {json}
        КОМПАНИЯ: {json}
        АНАЛИЗ: {результат}
        <|endoftext|>
        """
        for tender in tenders:
            # Примеры без компаний - для обучения распознаванию структуры тендера
            tender_text = self._format_tender_recognition(tender)
            self.examples.append(tender_text)
            
            # Примеры с компаниями - для обучения анализу соответствия
            for company in companies[:10]:  # Используем по 10 компаний на тендер
                match_text = self._format_company_tender_match(tender, company)
                self.examples.append(match_text)
    
    def _format_tender_recognition(self, tender: Dict) -> str:
        """Форматирование примера для распознавания тендера"""
        tender_json = json.dumps(tender, ensure_ascii=False, indent=2)
        
        # Извлекаем ключевые поля
        tender_type = tender.get('tender_type', 'N/A')
        basic_info = tender.get('basic_info', {})
        customer = tender.get('customer_info', {})
        
        text = f"""<|startoftext|>
ЗАДАЧА: Распознать структуру тендерной документации
ТЕНДЕР:
{tender_json}

РЕЗУЛЬТАТ:
Тип тендера: {tender_type}
Номер закупки: {basic_info.get('purchase_number') or basic_info.get('tender_number', 'N/A')}
Заказчик: {customer.get('name') or customer.get('company_name', 'N/A')}
ИНН заказчика: {customer.get('inn', 'N/A')}
Структура успешно распознана.
<|endoftext|>"""
        
        return text
    
    def _format_company_tender_match(self, tender: Dict, company: Dict) -> str:
        """Форматирование примера для анализа соответствия компании тендеру"""
        tender_json = json.dumps(tender, ensure_ascii=False, indent=2)
        company_json = json.dumps(company, ensure_ascii=False, indent=2)
        
        # Вычисляем процент соответствия и уязвимости
        match_score, vulnerabilities = self._calculate_match(tender, company)
        
        vuln_text = "\n".join([f"- {v}" for v in vulnerabilities]) if vulnerabilities else "Критических несоответствий не обнаружено"
        
        text = f"""<|startoftext|>
ЗАДАЧА: Определить соответствие компании тендеру
ТЕНДЕР:
{tender_json}

КОМПАНИЯ:
{company_json}

АНАЛИЗ:
Процент соответствия: {match_score}%
Уязвимые места:
{vuln_text}
<|endoftext|>"""
        
        return text
    
    def _calculate_match(self, tender: Dict, company: Dict) -> Tuple[int, List[str]]:
        """
        Вычисление процента соответствия и выявление уязвимостей
        (упрощенная версия для генерации обучающих данных)
        """
        score = 100
        vulnerabilities = []
        
        # Проверка финансовых возможностей
        tender_price = tender.get('financial_conditions', {}).get('initial_maximum_price') or \
                      tender.get('commercial_terms', {}).get('budget_max')
        
        if tender_price:
            try:
                tender_price = float(str(tender_price).replace(' ', ''))
                company_revenue = company.get('financial_info', {}).get('annual_revenue', 0)
                
                if company_revenue < tender_price * 0.5:
                    score -= 30
                    vulnerabilities.append(f"Недостаточная финансовая мощность: годовой оборот компании меньше 50% от стоимости тендера")
            except:
                pass
        
        # Проверка опыта
        tender_requirements = tender.get('special_requirements_44fz', {}) or tender.get('selection_criteria', {})
        min_experience = tender_requirements.get('min_experience_years', 0)
        company_experience = company.get('experience', {}).get('years_in_business', 0)
        
        if min_experience > company_experience:
            score -= 25
            vulnerabilities.append(f"Недостаточный опыт: требуется {min_experience} лет, у компании {company_experience} лет")
        
        # Проверка лицензий
        required_licenses = tender_requirements.get('required_licenses', [])
        company_licenses = company.get('licenses', [])
        
        missing_licenses = [lic for lic in required_licenses if lic not in str(company_licenses)]
        if missing_licenses:
            score -= 20
            vulnerabilities.append(f"Отсутствуют требуемые лицензии: {', '.join(missing_licenses)}")
        
        # Проверка региона
        tender_location = tender.get('customer_info', {}).get('location', '')
        company_location = company.get('contact_info', {}).get('location', '')
        
        if tender_location and company_location:
            if not any(word in company_location for word in tender_location.split()[:2]):
                score -= 10
                vulnerabilities.append(f"Несоответствие региона: тендер в {tender_location}, компания в {company_location}")
        
        return max(0, score), vulnerabilities
    
    def __len__(self):
        return len(self.examples)
    
    def __getitem__(self, idx):
        text = self.examples[idx]
        encodings = self.tokenizer(
            text,
            truncation=True,
            max_length=self.max_length,
            padding='max_length',
            return_tensors='pt'
        )
        
        return {
            'input_ids': encodings['input_ids'].squeeze(),
            'attention_mask': encodings['attention_mask'].squeeze(),
            'labels': encodings['input_ids'].squeeze()
        }


def train_model():
    """
    Основная функция обучения модели
    """
    # Параметры обучения
    MODEL_NAME = "sberbank-ai/rugpt3small_based_on_gpt2"  # ru-GPT2 модель от Сбербанка
    DATA_DIR = "data"
    COMPANIES_DIR = "companies"
    OUTPUT_DIR = "./tender_gpt2_model"
    MAX_LENGTH = 512
    
    # Оптимизация для RTX 3060 (12GB VRAM)
    BATCH_SIZE = 4  # Для 512 токенов на RTX 3060
    GRADIENT_ACCUMULATION_STEPS = 4  # Эффективный batch size = 16
    LEARNING_RATE = 5e-5
    NUM_EPOCHS = 3
    WARMUP_STEPS = 500
    
    # Проверка доступности GPU
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    logger.info(f"Используется устройство: {device}")
    
    if torch.cuda.is_available():
        logger.info(f"GPU: {torch.cuda.get_device_name(0)}")
        logger.info(f"Доступно VRAM: {torch.cuda.get_device_properties(0).total_memory / 1024**3:.2f} GB")
    
    # Загрузка токенизатора и модели
    logger.info(f"Загрузка модели {MODEL_NAME}...")
    tokenizer = GPT2Tokenizer.from_pretrained(MODEL_NAME)
    model = GPT2LMHeadModel.from_pretrained(MODEL_NAME)
    
    # Добавляем специальные токены если их нет
    special_tokens = {'pad_token': '<|pad|>', 'bos_token': '<|startoftext|>', 'eos_token': '<|endoftext|>'}
    num_added = tokenizer.add_special_tokens(special_tokens)
    
    if num_added > 0:
        model.resize_token_embeddings(len(tokenizer))
    
    model.to(device)
    
    # Создание датасета
    logger.info("Создание датасета...")
    dataset = TenderCompanyDataset(
        tokenizer=tokenizer,
        data_dir=DATA_DIR,
        companies_dir=COMPANIES_DIR,
        max_length=MAX_LENGTH
    )
    
    # Разделение на train/validation (90/10)
    train_size = int(0.9 * len(dataset))
    val_size = len(dataset) - train_size
    train_dataset, val_dataset = torch.utils.data.random_split(dataset, [train_size, val_size])
    
    logger.info(f"Размер обучающей выборки: {len(train_dataset)}")
    logger.info(f"Размер валидационной выборки: {len(val_dataset)}")
    
    # Data collator
    data_collator = DataCollatorForLanguageModeling(
        tokenizer=tokenizer,
        mlm=False  # GPT-2 использует causal language modeling
    )
    
    # Настройки обучения
    training_args = TrainingArguments(
        output_dir=OUTPUT_DIR,
        overwrite_output_dir=True,
        num_train_epochs=NUM_EPOCHS,
        per_device_train_batch_size=BATCH_SIZE,
        per_device_eval_batch_size=BATCH_SIZE,
        gradient_accumulation_steps=GRADIENT_ACCUMULATION_STEPS,
        learning_rate=LEARNING_RATE,
        warmup_steps=WARMUP_STEPS,
        logging_steps=50,
        save_steps=500,
        eval_steps=500,
        evaluation_strategy="steps",
        save_total_limit=3,
        fp16=True,  # Смешанная точность для экономии памяти
        dataloader_num_workers=4,
        load_best_model_at_end=True,
        metric_for_best_model="eval_loss",
        greater_is_better=False,
        report_to="none",
        gradient_checkpointing=True,  # Экономия памяти
    )
    
    # Создание тренера
    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        eval_dataset=val_dataset,
        data_collator=data_collator,
    )
    
    # Обучение
    logger.info("Начало обучения...")
    trainer.train()
    
    # Сохранение модели
    logger.info(f"Сохранение модели в {OUTPUT_DIR}...")
    trainer.save_model(OUTPUT_DIR)
    tokenizer.save_pretrained(OUTPUT_DIR)
    
    logger.info("Обучение завершено!")
    
    return trainer


def test_model(model_dir: str = "./tender_gpt2_model"):
    """
    Тестирование обученной модели
    """
    logger.info("Загрузка обученной модели...")
    tokenizer = GPT2Tokenizer.from_pretrained(model_dir)
    model = GPT2LMHeadModel.from_pretrained(model_dir)
    
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    model.to(device)
    model.eval()
    
    # Пример использования
    test_tender = {
        "tender_type": "44-ФЗ",
        "basic_info": {
            "purchase_number": "123456789",
            "purchase_name": "Поставка оборудования"
        },
        "financial_conditions": {
            "initial_maximum_price": 5000000
        }
    }
    
    test_company = {
        "company_name": "ООО Тестовая компания",
        "financial_info": {
            "annual_revenue": 10000000
        },
        "experience": {
            "years_in_business": 5
        }
    }
    
    prompt = f"""<|startoftext|>
ЗАДАЧА: Определить соответствие компании тендеру
ТЕНДЕР:
{json.dumps(test_tender, ensure_ascii=False, indent=2)}

КОМПАНИЯ:
{json.dumps(test_company, ensure_ascii=False, indent=2)}

АНАЛИЗ:"""
    
    inputs = tokenizer(prompt, return_tensors='pt', truncation=True, max_length=512)
    inputs = {k: v.to(device) for k, v in inputs.items()}
    
    logger.info("Генерация ответа...")
    with torch.no_grad():
        outputs = model.generate(
            inputs['input_ids'],
            max_length=768,
            num_return_sequences=1,
            temperature=0.7,
            top_p=0.9,
            do_sample=True,
            pad_token_id=tokenizer.pad_token_id,
            eos_token_id=tokenizer.eos_token_id
        )
    
    generated_text = tokenizer.decode(outputs[0], skip_special_tokens=False)
    logger.info(f"\n{'='*80}\nРезультат:\n{'='*80}\n{generated_text}\n{'='*80}")
    
    return generated_text


if __name__ == "__main__":
    # Обучение модели
    trainer = train_model()
    
    # Тестирование
    test_model()
