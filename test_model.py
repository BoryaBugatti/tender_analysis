# test_model.py
# Тесты для проверки качества обученной модели rugpt2_sft_model

import json
import re
import time
from pathlib import Path
from typing import Dict, List, Tuple

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer


class ModelTester:
    def __init__(self, model_path: str = "./rugpt2_sft_model"):
        self.model_path = Path(model_path)
        self.pct_re = re.compile(r"Процент соответствия:\s*(\d{1,3})\s*%", re.IGNORECASE)
        
        print(f"Загружаю модель из {self.model_path}...")
        self.tokenizer = AutoTokenizer.from_pretrained(str(self.model_path))
        self.model = AutoModelForCausalLM.from_pretrained(
            str(self.model_path),
            torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32
        )
        
        if torch.cuda.is_available():
            self.model = self.model.to("cuda")
            print("✓ Модель загружена на GPU")
        else:
            print("✓ Модель загружена на CPU")
    
    def generate(self, prompt: str, max_new_tokens: int = 512) -> str:
        """Генерирует ответ модели"""
        inputs = self.tokenizer(prompt, return_tensors="pt")
        
        if torch.cuda.is_available():
            inputs = {k: v.to("cuda") for k, v in inputs.items()}
        
        with torch.no_grad():
            outputs = self.model.generate(
                **inputs,
                max_new_tokens=max_new_tokens,
                temperature=0.7,
                top_p=0.9,
                do_sample=True,
                pad_token_id=self.tokenizer.pad_token_id or self.tokenizer.eos_token_id,
            )
        
        full_text = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
        
        # Убираем промпт из ответа
        if prompt in full_text:
            response = full_text.split(prompt)[-1].strip()
        else:
            response = full_text.strip()
        
        return response
    
    def extract_pct(self, text: str) -> int:
        """Извлекает процент из ответа"""
        match = self.pct_re.search(text)
        if match:
            return int(match.group(1))
        return -1  # не найден
    
    def test_basic_generation(self) -> Dict:
        """Тест 1: Проверка базовой генерации"""
        print("\n[TEST 1] Базовая генерация...")
        
        prompt = """### ЗАДАНИЕ
Оцени соответствие компании требованиям тендера. Дай разбор по блокам и итоговый процент.

### ТРЕБОВАНИЯ ТЕНДЕРА
Предмет: Поставка оборудования
НМЦК: 5000000 руб.
Регион: Москва
Требуемые лицензии: Допуск СРО
Требуемые сертификаты: ISO 9001
Мин. опыт: 3 лет
Мин. проектов: 10
Спец. требования: 24/7

### ДАННЫЕ КОМПАНИИ
Название: ООО Тест
Регион: Москва
Опыт: 5 лет
Проектов: 20
Опыт гос. контрактов: Да
Лицензии: Допуск СРО
Сертификаты: ISO 9001
Доступный бюджет: 10000000 руб.
24/7: Да
Гарантия: 12 мес.

### ОТВЕТ
"""
        
        start_time = time.time()
        response = self.generate(prompt)
        gen_time = time.time() - start_time
        
        pct = self.extract_pct(response)
        
        result = {
            "status": "PASS" if pct >= 0 and len(response) > 50 else "FAIL",
            "response_length": len(response),
            "extracted_pct": pct,
            "generation_time_sec": round(gen_time, 2),
            "response_preview": response[:200] + "..." if len(response) > 200 else response
        }
        
        print(f"  Status: {result['status']}")
        print(f"  Процент: {pct}%")
        print(f"  Время генерации: {gen_time:.2f} сек")
        
        return result
    
    def test_high_match_case(self) -> Dict:
        """Тест 2: Высокое соответствие (должен быть >80%)"""
        print("\n[TEST 2] Высокое соответствие...")
        
        prompt = """### ЗАДАНИЕ
Оцени соответствие компании требованиям тендера. Дай разбор по блокам и итоговый процент.

### ТРЕБОВАНИЯ ТЕНДЕРА
Предмет: Консультационные услуги
НМЦК: 1000000 руб.
Регион: Санкт-Петербург
Требуемые лицензии: не указаны
Требуемые сертификаты: не указаны
Мин. опыт: 1 лет
Мин. проектов: 5
Спец. требования: нет

### ДАННЫЕ КОМПАНИИ
Название: ООО ПрофКонсалт
Регион: Санкт-Петербург
Опыт: 10 лет
Проектов: 100
Опыт гос. контрактов: Да
Лицензии: нет
Сертификаты: ISO 9001, ISO 27001
Доступный бюджет: 50000000 руб.
24/7: Да
Гарантия: 24 мес.

### ОТВЕТ
"""
        
        response = self.generate(prompt)
        pct = self.extract_pct(response)
        
        expected_high = pct >= 80
        
        result = {
            "status": "PASS" if expected_high else "FAIL",
            "extracted_pct": pct,
            "expected": ">80%",
            "response_preview": response[:150]
        }
        
        print(f"  Status: {result['status']}")
        print(f"  Процент: {pct}% (ожидалось >80%)")
        
        return result
    
    def test_low_match_case(self) -> Dict:
        """Тест 3: Низкое соответствие (должен быть <60%)"""
        print("\n[TEST 3] Низкое соответствие...")
        
        prompt = """### ЗАДАНИЕ
Оцени соответствие компании требованиям тендера. Дай разбор по блокам и итоговый процент.

### ТРЕБОВАНИЯ ТЕНДЕРА
Предмет: Строительство
НМЦК: 100000000 руб.
Регион: Москва
Требуемые лицензии: Допуск СРО, Лицензия ФСТЭК
Требуемые сертификаты: ISO 9001, ISO 45001
Мин. опыт: 10 лет
Мин. проектов: 50
Спец. требования: Наличие собственного склада, 24/7

### ДАННЫЕ КОМПАНИИ
Название: ООО Новичок
Регион: Новосибирск
Опыт: 1 лет
Проектов: 2
Опыт гос. контрактов: Нет
Лицензии: нет
Сертификаты: нет
Доступный бюджет: 5000000 руб.
24/7: Нет
Гарантия: 6 мес.

### ОТВЕТ
"""
        
        response = self.generate(prompt)
        pct = self.extract_pct(response)
        
        expected_low = pct < 60
        
        result = {
            "status": "PASS" if expected_low else "FAIL",
            "extracted_pct": pct,
            "expected": "<60%",
            "response_preview": response[:150]
        }
        
        print(f"  Status: {result['status']}")
        print(f"  Процент: {pct}% (ожидалось <60%)")
        
        return result
    
    def test_format_consistency(self) -> Dict:
        """Тест 4: Проверка структуры ответа"""
        print("\n[TEST 4] Проверка формата ответа...")
        
        prompt = """### ЗАДАНИЕ
Оцени соответствие компании требованиям тендера. Дай разбор по блокам и итоговый процент.

### ТРЕБОВАНИЯ ТЕНДЕРА
Предмет: ИТ-услуги
НМЦК: 3000000 руб.
Регион: Екатеринбург
Требуемые лицензии: нет
Требуемые сертификаты: ISO 27001
Мин. опыт: 2 лет
Мин. проектов: 10
Спец. требования: 24/7

### ДАННЫЕ КОМПАНИИ
Название: ООО ИТСервис
Регион: Екатеринбург
Опыт: 3 лет
Проектов: 15
Опыт гос. контрактов: Да
Лицензии: нет
Сертификаты: ISO 27001
Доступный бюджет: 5000000 руб.
24/7: Да
Гарантия: 12 мес.

### ОТВЕТ
"""
        
        response = self.generate(prompt)
        
        # Проверяем наличие ключевых блоков
        has_licenses = "Лицензии" in response
        has_certs = "Сертификаты" in response or "сертификат" in response.lower()
        has_experience = "Опыт" in response or "опыт" in response.lower()
        has_pct = self.extract_pct(response) >= 0
        
        checks_passed = sum([has_licenses, has_certs, has_experience, has_pct])
        
        result = {
            "status": "PASS" if checks_passed >= 3 else "FAIL",
            "has_licenses_block": has_licenses,
            "has_certs_block": has_certs,
            "has_experience_block": has_experience,
            "has_pct": has_pct,
            "checks_passed": f"{checks_passed}/4"
        }
        
        print(f"  Status: {result['status']}")
        print(f"  Проверок пройдено: {checks_passed}/4")
        
        return result
    
    def test_batch_performance(self, n_samples: int = 5) -> Dict:
        """Тест 5: Производительность на батче"""
        print(f"\n[TEST 5] Тест производительности ({n_samples} примеров)...")
        
        prompt_template = """### ЗАДАНИЕ
Оцени соответствие компании требованиям тендера. Дай разбор по блокам и итоговый процент.

### ТРЕБОВАНИЯ ТЕНДЕРА
Предмет: Тест {i}
НМЦК: 5000000 руб.
Регион: Москва
Требуемые лицензии: нет
Требуемые сертификаты: нет
Мин. опыт: 2 лет
Мин. проектов: 5
Спец. требования: нет

### ДАННЫЕ КОМПАНИИ
Название: ООО Компания {i}
Регион: Москва
Опыт: 3 лет
Проектов: 10
Опыт гос. контрактов: Да
Лицензии: нет
Сертификаты: нет
Доступный бюджет: 10000000 руб.
24/7: Нет
Гарантия: 12 мес.

### ОТВЕТ
"""
        
        times = []
        pcts = []
        
        for i in range(n_samples):
            prompt = prompt_template.format(i=i+1)
            start = time.time()
            response = self.generate(prompt, max_new_tokens=256)
            gen_time = time.time() - start
            
            times.append(gen_time)
            pct = self.extract_pct(response)
            if pct >= 0:
                pcts.append(pct)
        
        avg_time = sum(times) / len(times)
        
        result = {
            "status": "PASS" if avg_time < 10 else "WARN",  # >10 сек слишком медленно
            "n_samples": n_samples,
            "avg_time_sec": round(avg_time, 2),
            "min_time_sec": round(min(times), 2),
            "max_time_sec": round(max(times), 2),
            "pct_extraction_rate": f"{len(pcts)}/{n_samples}"
        }
        
        print(f"  Status: {result['status']}")
        print(f"  Среднее время: {avg_time:.2f} сек")
        print(f"  Процент извлечён: {len(pcts)}/{n_samples}")
        
        return result
    
    def run_all_tests(self) -> Dict:
        """Запускает все тесты"""
        print("="*60)
        print("ТЕСТИРОВАНИЕ МОДЕЛИ rugpt2_sft_model")
        print("="*60)
        
        results = {
            "model_path": str(self.model_path),
            "device": "cuda" if torch.cuda.is_available() else "cpu",
            "tests": {}
        }
        
        # Запуск тестов
        results["tests"]["test_1_basic"] = self.test_basic_generation()
        results["tests"]["test_2_high_match"] = self.test_high_match_case()
        results["tests"]["test_3_low_match"] = self.test_low_match_case()
        results["tests"]["test_4_format"] = self.test_format_consistency()
        results["tests"]["test_5_performance"] = self.test_batch_performance()
        
        # Подсчёт статистики
        total_tests = len(results["tests"])
        passed = sum(1 for t in results["tests"].values() if t["status"] == "PASS")
        
        results["summary"] = {
            "total_tests": total_tests,
            "passed": passed,
            "failed": total_tests - passed,
            "pass_rate": f"{passed/total_tests*100:.1f}%"
        }
        
        print("\n" + "="*60)
        print("ИТОГИ ТЕСТИРОВАНИЯ")
        print("="*60)
        print(f"Всего тестов: {total_tests}")
        print(f"Пройдено: {passed}")
        print(f"Провалено: {total_tests - passed}")
        print(f"Pass rate: {results['summary']['pass_rate']}")
        
        return results


if __name__ == "__main__":
    tester = ModelTester("./rugpt2_sft_model")
    results = tester.run_all_tests()
    
    # Сохраняем результаты
    output_path = Path("test_results.json")
    with output_path.open("w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    
    print(f"\n✓ Результаты сохранены в {output_path}")
