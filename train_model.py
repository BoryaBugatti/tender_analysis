# train_model.py
# Полностью рабочий SFT-тренер для ru-GPT2 (ai-forever/rugpt3small_based_on_gpt2)
# Читает dataset_sft/train.jsonl (формат: prompt, completion, meta)

import argparse
import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import torch
from torch.utils.data import Dataset
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    Trainer,
    TrainingArguments,
    set_seed,
)

PCT_RE = re.compile(r"Процент соответствия:\s*(\d{1,3})\s*%", re.IGNORECASE)


# -----------------------------
# JSONL loading
# -----------------------------
def read_jsonl(path: Path, max_samples: int = 0) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            if max_samples and len(rows) >= max_samples:
                break
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
                rows.append(obj)
            except Exception:
                continue
    return rows


def validate_row(obj: Dict[str, Any]) -> bool:
    return isinstance(obj.get("prompt"), str) and isinstance(obj.get("completion"), str)


def extract_pct_from_meta(obj: Dict[str, Any]) -> Optional[int]:
    try:
        pct = obj.get("meta", {}).get("pct", None)
        if isinstance(pct, int) and 0 <= pct <= 100:
            return pct
    except Exception:
        pass
    return None


def extract_pct_from_completion(completion: str) -> Optional[int]:
    m = PCT_RE.search(completion or "")
    if not m:
        return None
    v = int(m.group(1))
    return v if 0 <= v <= 100 else None


# -----------------------------
# Prompt builders
# -----------------------------
def build_prompt_with_meta_json(prompt: str, meta: Dict[str, Any], pretty: bool = False) -> str:
    """
    Вставляет meta.tender/meta.company в prompt, чтобы модель привыкала к JSON-структуре.
    Вставляем перед "### ОТВЕТ", если маркер найден.
    """
    tender = meta.get("tender", {})
    company = meta.get("company", {})
    dump_kwargs = dict(ensure_ascii=False, indent=2) if pretty else dict(ensure_ascii=False)

    meta_block = (
        "\n\n### META_JSON\n"
        "tender:\n"
        f"{json.dumps(tender, **dump_kwargs)}\n"
        "company:\n"
        f"{json.dumps(company, **dump_kwargs)}\n"
    )

    marker = "### ОТВЕТ"
    if marker in prompt:
        return prompt.replace(marker, meta_block + "\n" + marker)
    return prompt + meta_block


# -----------------------------
# Dataset (padding=max_length in __getitem__)
# -----------------------------
class PromptCompletionDataset(Dataset):
    def __init__(
        self,
        rows: List[Dict[str, Any]],
        tokenizer,
        max_length: int,
        prompt_style: str = "raw",   # raw | meta_json
        meta_pretty: bool = False,
    ):
        self.rows = rows
        self.tok = tokenizer
        self.max_length = max_length
        self.prompt_style = prompt_style
        self.meta_pretty = meta_pretty

    def __len__(self):
        return len(self.rows)

    def _format(self, obj: Dict[str, Any]) -> Tuple[str, str]:
        prompt = obj["prompt"]
        completion = obj["completion"]

        if self.prompt_style == "meta_json":
            meta = obj.get("meta", {}) if isinstance(obj.get("meta", {}), dict) else {}
            prompt = build_prompt_with_meta_json(prompt, meta, pretty=self.meta_pretty)

        if not prompt.endswith("\n"):
            prompt += "\n"

        full_text = prompt + completion
        return prompt, full_text

    def __getitem__(self, idx: int):
        obj = self.rows[idx]
        prompt, full_text = self._format(obj)

        # Фиксируем одинаковую длину у input_ids/labels -> никаких ValueError при батчинге
        enc = self.tok(
            full_text,
            padding="max_length",
            truncation=True,
            max_length=self.max_length,
            return_tensors="pt",
        )

        p_enc = self.tok(
            prompt,
            padding=False,
            truncation=True,
            max_length=self.max_length,
            return_tensors="pt",
        )

        input_ids = enc["input_ids"].squeeze(0)          # (max_length,)
        attention_mask = enc["attention_mask"].squeeze(0)

        prompt_len = min(int(p_enc["input_ids"].shape[1]), self.max_length)

        labels = input_ids.clone()
        labels[:prompt_len] = -100                       # loss только на completion
        labels[attention_mask == 0] = -100               # игнор pad

        return {
            "input_ids": input_ids,
            "attention_mask": attention_mask,
            "labels": labels,
        }


class TorchStackCollator:
    def __call__(self, features: List[Dict[str, torch.Tensor]]) -> Dict[str, torch.Tensor]:
        return {k: torch.stack([f[k] for f in features], dim=0) for k in features[0]}


# -----------------------------
# Optional: balance by pct
# -----------------------------
def maybe_balance_rows(rows: List[Dict[str, Any]], seed: int, max_per_pct: int) -> List[Dict[str, Any]]:
    """
    Ограничивает количество примеров на каждый pct, чтобы уменьшить "залипание".
    pct берём из meta.pct (если нет — пытаемся извлечь из completion).
    """
    rnd = random.Random(seed)
    buckets = defaultdict(list)

    for r in rows:
        pct = extract_pct_from_meta(r)
        if pct is None:
            pct = extract_pct_from_completion(r.get("completion", ""))
        if pct is None:
            pct = -1
        buckets[pct].append(r)

    out = []
    for pct, items in buckets.items():
        rnd.shuffle(items)
        if max_per_pct > 0:
            items = items[:max_per_pct]
        out.extend(items)

    rnd.shuffle(out)
    return out


def print_dataset_stats(rows: List[Dict[str, Any]]):
    pct_list = []
    missing_meta = 0
    for r in rows:
        pct = extract_pct_from_meta(r)
        if pct is None:
            missing_meta += 1
            pct = extract_pct_from_completion(r.get("completion", ""))
        if pct is not None:
            pct_list.append(pct)

    print(f"[stats] rows={len(rows)} | with_meta_pct_missing={missing_meta}")
    if pct_list:
        c = Counter(pct_list)
        most = c.most_common(10)
        print("[stats] top pct:", most)
        top_pct, top_cnt = most[0]
        print(f"[stats] top_pct_share={top_cnt/len(pct_list):.3f}")


# -----------------------------
# Main
# -----------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train_path", type=str, default="dataset_sft/train.jsonl")
    ap.add_argument("--model_name", type=str, default="ai-forever/rugpt3small_based_on_gpt2")
    ap.add_argument("--out_dir", type=str, default="./rugpt2_sft_model")

    ap.add_argument("--max_length", type=int, default=512)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--val_ratio", type=float, default=0.05)
    ap.add_argument("--max_samples", type=int, default=0)

    # RTX 3060 friendly defaults
    ap.add_argument("--per_device_batch", type=int, default=4)
    ap.add_argument("--grad_accum", type=int, default=4)
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--lr", type=float, default=5e-5)

    ap.add_argument("--prompt_style", type=str, default="raw", choices=["raw", "meta_json"])
    ap.add_argument("--meta_pretty", action="store_true")

    ap.add_argument("--balance_pct", action="store_true")
    ap.add_argument("--max_per_pct", type=int, default=0)

    # шаги логирования/сейва
    ap.add_argument("--logging_steps", type=int, default=50)
    ap.add_argument("--save_steps", type=int, default=500)
    ap.add_argument("--eval_steps", type=int, default=500)

    args = ap.parse_args()
    set_seed(args.seed)

    # небольшое ускорение на Ampere (3060)
    torch.backends.cuda.matmul.allow_tf32 = True

    train_path = Path(args.train_path)
    if not train_path.exists():
        raise FileNotFoundError(f"Не найден файл: {train_path.resolve()}")

    rows = read_jsonl(train_path, max_samples=args.max_samples)
    rows = [r for r in rows if validate_row(r)]
    if not rows:
        raise RuntimeError("В train.jsonl нет валидных строк с ключами prompt/completion.")

    print_dataset_stats(rows)

    if args.balance_pct:
        rows = maybe_balance_rows(rows, seed=args.seed, max_per_pct=args.max_per_pct)
        print("[balance] after balancing:")
        print_dataset_stats(rows)

    random.shuffle(rows)
    val_size = max(1, int(len(rows) * args.val_ratio))
    val_rows = rows[:val_size]
    tr_rows = rows[val_size:]
    print(f"Total={len(rows)} | train={len(tr_rows)} | val={len(val_rows)}")

    tokenizer = AutoTokenizer.from_pretrained(args.model_name)

    # GPT2-like tokenizer: добавим pad_token если отсутствует
    if tokenizer.pad_token is None:
        tokenizer.add_special_tokens({"pad_token": "<|pad|>"})

    # FIX: use_safetensors=True для обхода требования torch>=2.6
    model = AutoModelForCausalLM.from_pretrained(
        args.model_name,
        use_safetensors=True
    )
    model.resize_token_embeddings(len(tokenizer))

    # важно при gradient_checkpointing
    model.config.use_cache = False

    train_ds = PromptCompletionDataset(
        tr_rows,
        tokenizer=tokenizer,
        max_length=args.max_length,
        prompt_style=args.prompt_style,
        meta_pretty=args.meta_pretty,
    )
    val_ds = PromptCompletionDataset(
        val_rows,
        tokenizer=tokenizer,
        max_length=args.max_length,
        prompt_style=args.prompt_style,
        meta_pretty=args.meta_pretty,
    )

    training_args = TrainingArguments(
        output_dir=args.out_dir,
        overwrite_output_dir=True,
        num_train_epochs=args.epochs,
        learning_rate=args.lr,

        per_device_train_batch_size=args.per_device_batch,
        per_device_eval_batch_size=args.per_device_batch,
        gradient_accumulation_steps=args.grad_accum,

        eval_strategy="steps",
        eval_steps=args.eval_steps,
        save_steps=args.save_steps,
        logging_steps=args.logging_steps,
        save_total_limit=2,

        fp16=torch.cuda.is_available(),
        gradient_checkpointing=True,

        report_to="none",
        load_best_model_at_end=True,
        metric_for_best_model="eval_loss",
        greater_is_better=False,
    )

    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_ds,
        eval_dataset=val_ds,
        data_collator=TorchStackCollator(),
    )

    print("Начинаем обучение...")
    trainer.train()

    Path(args.out_dir).mkdir(parents=True, exist_ok=True)
    trainer.save_model(args.out_dir)
    tokenizer.save_pretrained(args.out_dir)

    (Path(args.out_dir) / "train_config.json").write_text(
        json.dumps(vars(args), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Модель сохранена в: {args.out_dir}")


if __name__ == "__main__":
    main()
