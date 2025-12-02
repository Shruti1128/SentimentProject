# Employee Sentiment Analysis — Shruti Jha

This project performs end-to-end sentiment analysis on an internal communication dataset (Enron-style).
It covers:

Data cleaning

Sentiment labeling (Positive / Neutral / Negative)

Monthly sentiment scoring

Employee ranking

Flight-risk detection

Linear regression for sentiment trends

Visualizations

Automatic ZIP packaging for submission

Everything is fully automated through two Python scripts.

 Project Structure
Sentiment_Project/
│
├── data/
│   ├── test.csv                # Raw dataset (input)
│   └── clean_test.csv          # Cleaned dataset (output of dataset.py)
│
├── outputs/                    # Generated analysis outputs
│   ├── labeled_data.csv
│   ├── sentiment_counts.csv
│   ├── monthly_employee_scores.csv
│   ├── top_positive_employees.json
│   ├── top_negative_employees.json
│   ├── flight_risks.csv
│   ├── flight_risks.txt
│   ├── regression_metrics.txt
│   ├── regression_coefficients.csv
│   └── summary.json
│
├── visualizations/
│   ├── sentiment_distribution.png
│   └── monthly_sentiment_counts.png
│
├── dataset.py                  # Data cleaning script
├── run_analysis.py             # Full analysis pipeline
└── ShrutiJha_AI-project-submission.zip   # Final submission zip

 Setup Instructions
1. (Optional) Create & activate a virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

2. Install Dependencies

You can install via requirements.txt (recommended):

pip install -r requirements.txt


Or manually:

pip install vaderSentiment scikit-learn matplotlib pandas joblib

 How to Run the Project
Step 1 — Clean the raw dataset

This script parses the messy Enron-style messages and outputs a clean CSV.

python dataset.py


This produces:

data/clean_test.csv

Step 2 — Run the full analysis

This executes sentiment analysis, scoring, ranking, flight risk, regression, and visualizations.

python run_analysis.py


When complete, the script prints:

✔ ANALYSIS COMPLETE!
Outputs saved in: outputs/
Visualizations saved in: visualizations/
Submission ZIP created: ShrutiJha_AI-project-submission.zip

 What the Analysis Produces
Sentiment Outputs

Positive, Neutral, Negative labels

Compound sentiment scores

Sentiment distribution chart

Monthly Insights

Monthly employee sentiment scores

Ranking of top positive & negative employees

Flight-risk detection (>=4 negative messages in 30 days)

Regression Model

Simple linear regression predicting monthly sentiment

RMSE + R² metrics

Learned coefficients

Trained model saved (.joblib)

Submission ZIP

Automatically packaged and ready to send.