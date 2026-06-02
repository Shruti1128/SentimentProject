# 😊 Real-Time Facial Emotion Detection

A deep learning system that detects human emotions in real-time from webcam feed using a Convolutional Neural Network trained on the FER-2013 dataset.

---

## 📌 Overview

This project tackles the problem of automatically recognising human facial expressions from live video — something that has applications in mental health monitoring, human-computer interaction, accessibility tools, and customer experience analysis.

The model classifies faces into 7 emotion categories in real time: **Angry, Disgust, Fear, Happy, Sad, Surprise, Neutral** — processing each frame through a trained CNN and overlaying the predicted emotion directly on the video feed.

---

## 🧠 How It Works

1. **Face Detection** — OpenCV's Haar Cascade detects face regions in each video frame
2. **Preprocessing** — Detected face is cropped, grayscaled, and resized to 48×48
3. **Emotion Classification** — CNN predicts the emotion from the preprocessed face patch
4. **Real-Time Overlay** — Predicted label and confidence score rendered on the live frame

---

## 📊 Model Performance

| Metric | Score |
|--------|-------|
| Validation Accuracy | **89%** |
| Dataset | FER-2013 |
| Classes | 7 emotions |
| Input size | 48 × 48 grayscale |

---

## 🏗️ Model Architecture

- Custom CNN with multiple Conv2D + BatchNorm + MaxPooling blocks
- Dropout layers for regularisation
- Softmax output over 7 emotion classes
- Trained with categorical cross-entropy loss and Adam optimizer

---

## 🎯 Real-World Applications

- Mental health and stress monitoring
- Accessibility tools for non-verbal communication
- Customer sentiment analysis in retail/service environments
- Interactive human-computer interfaces
- Driver drowsiness and attention detection

---

## 🛠️ Tech Stack

| Category | Tools |
|----------|-------|
| Deep Learning | TensorFlow, Keras |
| Computer Vision | OpenCV |
| Dataset | FER-2013 |
| Language | Python |

---

## 🚀 Getting Started

```bash
# Clone the repository
git clone https://github.com/Shruti1128/facial-emotion-detection.git
cd facial-emotion-detection

# Install dependencies
pip install -r requirements.txt

# Run real-time detection
python detect_emotion.py
```

Your webcam will open automatically. Press `Q` to quit.

---

## 📁 Project Structure

```
├── model/
│   └── emotion_model.h5        # Trained CNN weights
├── src/
│   ├── train.py                # Model training script
│   ├── detect_emotion.py       # Real-time webcam inference
│   └── utils.py                # Preprocessing utilities
├── data/
│   └── fer2013.csv             # FER-2013 dataset
├── requirements.txt
└── README.md
```

---

## 👩‍💻 Author

**Shruti Jha**
B.Tech in Computer Science (AI & ML) — Sikkim Manipal Institute of Technology

[![GitHub](https://img.shields.io/badge/GitHub-Follow-black)](https://github.com/Shruti1128)

---

## 📄 License

This project is open source and available under the [MIT License](LICENSE).
