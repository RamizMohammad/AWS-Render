from transformers import AutoModelForSequenceClassification, AutoTokenizer
import torch
import torch.nn.functional as F

# Load the Hinglish offensive language detection model
model_name = "avichr/Hinglish-Offensive-Language-Detection"
model = AutoModelForSequenceClassification.from_pretrained(model_name)
tokenizer = AutoTokenizer.from_pretrained(model_name)

def classify_post(text):
    inputs = tokenizer(text, return_tensors="pt", truncation=True)
    with torch.no_grad():
        outputs = model(**inputs)
        probs = F.softmax(outputs.logits, dim=-1)

    labels = ["not offensive", "offensive", "abusive", "hate speech"]
    result = {label: float(prob) for label, prob in zip(labels, probs[0])}
    return result

text = "Sala mullah terrorist hai"
print(classify_post(text))
