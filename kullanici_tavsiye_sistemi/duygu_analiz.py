from dataclasses import dataclass
from typing import List, Dict, Optional

import numpy as np

try:
    import torch
    from transformers import AutoTokenizer, AutoModelForSequenceClassification
except ImportError:  # transformers/torch henüz kurulmamış olabilir
    torch = None
    AutoTokenizer = None
    AutoModelForSequenceClassification = None


@dataclass
class DuyguAnalizSonucu:
    pozitif_yuzde: float
    negatif_yuzde: float
    notr_yuzde: float
    ortalama_puan: float  # -1 (çok negatif) ile +1 (çok pozitif) arası
    ham_skorlar: List[Dict[str, float]]


class BERTurkDuyguAnaliz:
    """
    BERTurk tabanlı duygu analizi.

    Varsayılan olarak ./berturk_final_model klasöründen yükler.
    Yükleme başarısız olursa basit kelime-temelli yedek (fallback) analizi kullanır.
    """

    def __init__(self, model_path: str = "./berturk_final_model", device: Optional[str] = None):
        self.model_path = model_path
        self.device = device
        self._model = None
        self._tokenizer = None
        self._id2label = None
        self._load_error: Optional[str] = None
        self._load_model_if_possible()

    def _load_model_if_possible(self) -> None:
        if torch is None or AutoTokenizer is None or AutoModelForSequenceClassification is None:
            self._load_error = "transformers/torch yüklü değil, kelime-temelli yedek mod kullanılacak."
            return

        try:
            self._tokenizer = AutoTokenizer.from_pretrained(self.model_path)
            self._model = AutoModelForSequenceClassification.from_pretrained(self.model_path)
            self._model.eval()
            if self.device is None:
                self.device = "cuda" if torch.cuda.is_available() else "cpu"
            self._model.to(self.device)

            # id2label yoksa varsay
            id2label = getattr(self._model.config, "id2label", None)
            if not id2label:
                id2label = {0: "NEGATIVE", 1: "NEUTRAL", 2: "POSITIVE"}
            self._id2label = {int(k): v for k, v in id2label.items()} if isinstance(id2label, dict) else id2label
        except Exception as exc:  # model yoksa / path yanlışsa
            self._load_error = f"Model yüklenemedi: {exc}. Kelime-temelli yedek mod kullanılacak."
            self._model = None
            self._tokenizer = None

    # --- Yedek (fallback) kelime-temelli analiz ---
    _POZITIF_KELIMELER = [
        "kazanç",
        "kâr",
        "yükseliş",
        "pozitif",
        "mutlu",
        "harika",
        "iyi",
        "güzel",
        "güven",
    ]
    _NEGATIF_KELIMELER = [
        "kayıp",
        "zarar",
        "düştü",
        "negatif",
        "kötü",
        "berbat",
        "panik",
        "korku",
        "endişe",
        "stres",
    ]

    def _fallback_analiz(self, yorum: str) -> Dict[str, float]:
        metin = yorum.lower()
        pos = sum(1 for k in self._POZITIF_KELIMELER if k in metin)
        neg = sum(1 for k in self._NEGATIF_KELIMELER if k in metin)
        total = pos + neg
        if total == 0:
            return {"pozitif": 0.33, "negatif": 0.33, "notr": 0.34}
        pozitif = pos / total
        negatif = neg / total
        notr = max(0.0, 1.0 - pozitif - negatif)
        return {"pozitif": pozitif, "negatif": negatif, "notr": notr}

    def _bert_analiz(self, yorum: str) -> Dict[str, float]:
        assert self._model is not None and self._tokenizer is not None
        encoding = self._tokenizer(
            yorum,
            return_tensors="pt",
            truncation=True,
            padding=True,
            max_length=128,
        )
        encoding = {k: v.to(self.device) for k, v in encoding.items()}
        with torch.no_grad():
            outputs = self._model(**encoding)
            probs = torch.softmax(outputs.logits, dim=-1).cpu().numpy()[0]

        # Etiket isimlerine göre pozitif/negatif/nötr haritası
        label_scores: Dict[str, float] = {"pozitif": 0.0, "negatif": 0.0, "notr": 0.0}
        for idx, p in enumerate(probs):
            label = self._id2label[idx] if isinstance(self._id2label, dict) else self._id2label[idx]
            label_upper = label.upper()
            if "POS" in label_upper:
                label_scores["pozitif"] += float(p)
            elif "NEG" in label_upper:
                label_scores["negatif"] += float(p)
            else:
                label_scores["notr"] += float(p)

        # Normalizasyon
        toplam = sum(label_scores.values()) or 1.0
        for k in label_scores:
            label_scores[k] /= toplam

        return label_scores

    def analiz_et(self, yorumlar: List[str]) -> DuyguAnalizSonucu:
        """
        Yorum listesini analiz eder ve genel ruh halini özetler.
        """
        if not yorumlar:
            return DuyguAnalizSonucu(
                pozitif_yuzde=0.0,
                negatif_yuzde=0.0,
                notr_yuzde=100.0,
                ortalama_puan=0.0,
                ham_skorlar=[],
            )

        ham_skorlar: List[Dict[str, float]] = []

        for yorum in yorumlar:
            if self._model is not None:
                skor = self._bert_analiz(yorum)
            else:
                skor = self._fallback_analiz(yorum)
            ham_skorlar.append(skor)

        pozitifler = [s["pozitif"] for s in ham_skorlar]
        negatifler = [s["negatif"] for s in ham_skorlar]
        notrler = [s["notr"] for s in ham_skorlar]

        pozitif_ort = float(np.mean(pozitifler)) if pozitifler else 0.0
        negatif_ort = float(np.mean(negatifler)) if negatifler else 0.0
        notr_ort = float(np.mean(notrler)) if notrler else 0.0

        toplam = pozitif_ort + negatif_ort + notr_ort or 1.0
        pozitif_yuzde = pozitif_ort / toplam * 100
        negatif_yuzde = negatif_ort / toplam * 100
        notr_yuzde = notr_ort / toplam * 100

        # Duygu puanı: pozitif - negatif ([-1, 1])
        ortalama_puan = float(pozitif_ort - negatif_ort)

        return DuyguAnalizSonucu(
            pozitif_yuzde=pozitif_yuzde,
            negatif_yuzde=negatif_yuzde,
            notr_yuzde=notr_yuzde,
            ortalama_puan=ortalama_puan,
            ham_skorlar=ham_skorlar,
        )

