import onnxruntime as ort
from transformers import AutoTokenizer
import numpy as np

class ONNXHinglishModerator:
    def __init__(self, model_path="models/hinglish_moderator.onnx", offensive_labels=None):
        self.tokenizer = AutoTokenizer.from_pretrained("meghanabhange/Hinglish-Bert-Class")
        self.session = ort.InferenceSession(model_path)
        self.input_names = [inp.name for inp in self.session.get_inputs()]
        self.output_name = self.session.get_outputs()[0].name
        self.offensive_labels = offensive_labels or ["offensive", "abusive", "hate"]
        self.id2label = {0: "hate", 1: "abusive", 2: "offensive", 3: "benign"}  # fixed from original model

    def is_offensive(self, text: str) -> bool:
        try:
            tokens = self.tokenizer(text, return_tensors="np", padding=True, truncation=True)
            ort_inputs = {
                "input_ids": tokens["input_ids"],
                "attention_mask": tokens["attention_mask"]
            }
            logits = self.session.run([self.output_name], ort_inputs)[0]
            pred = np.argmax(logits, axis=1)[0]
            label = self.id2label[pred].lower()
            return label in self.offensive_labels
        except Exception as e:
            print(f"[ONNX Moderator Error] {e}")
            return False
