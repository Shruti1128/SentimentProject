# run_analysis.py
# Run this after dataset.py created data/clean_test.csv
# Usage: python run_analysis.py

from pathlib import Path
import pandas as pd, numpy as np, matplotlib.pyplot as plt, os, json, zipfile
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, r2_score
import joblib

ROOT = Path('.').resolve()
data_dir = ROOT / 'data'
out_dir = ROOT / 'outputs'
viz_dir = ROOT / 'visualizations'
for d in (out_dir, viz_dir):
    d.mkdir(exist_ok=True)

clean_path = data_dir / 'clean_test.csv'
if not clean_path.exists():
    raise SystemExit(f"Expected cleaned file at {clean_path}. Please run dataset.py first.")

# Load cleaned data
df = pd.read_csv(clean_path, encoding='utf-8', dtype=str).fillna('')

# Normalize column names
rename_map = {}
for c in df.columns:
    lc = c.lower().strip()
    if lc == 'subject': rename_map[c] = 'subject'
    if lc == 'body': rename_map[c] = 'body'
    if lc == 'date': rename_map[c] = 'date'
    if lc == 'from': rename_map[c] = 'from'
df = df.rename(columns=rename_map)

# Build unified text field
if 'subject' in df.columns and 'body' in df.columns:
    df['text'] = (df['subject'].astype(str) + ". " + df['body'].astype(str)).str.strip()
elif 'body' in df.columns:
    df['text'] = df['body'].astype(str)
else:
    df['text'] = df.iloc[:,0].astype(str)

# Parse dates
df['date_parsed'] = pd.to_datetime(df.get('date', ''), errors='coerce')

# Backup date parsing if too many NaTs
if df['date_parsed'].isna().sum() > len(df) * 0.5:
    import re
    def try_parse_date(s):
        m = re.search(r'(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})', str(s))
        if not m: return pd.NaT
        mo, da, yr = m.group(1), m.group(2), m.group(3)
        if len(yr) == 2:
            yr = "20" + yr if int(yr) < 50 else "19" + yr
        try:
            return pd.to_datetime(f"{mo}/{da}/{yr}")
        except:
            return pd.NaT
    df['date_parsed'] = df['date'].apply(try_parse_date)

df['date_parsed'] = df['date_parsed'].fillna(pd.Timestamp("2000-01-01"))

# Sentiment labeling
analyzer = SentimentIntensityAnalyzer()

def vader_label(text):
    vs = analyzer.polarity_scores(str(text))
    c = vs['compound']
    if c >= 0.05: return 'Positive', c
    if c <= -0.05: return 'Negative', c
    return 'Neutral', c

labels = df['text'].apply(lambda t: vader_label(t))
df['sentiment'] = labels.map(lambda x: x[0])
df['sentiment_score'] = labels.map(lambda x: x[1])

# Save labeled dataset
df.to_csv(out_dir / "labeled_data.csv", index=False, encoding='utf-8')

# Save sentiment counts
df['sentiment'].value_counts().to_csv(out_dir / "sentiment_counts.csv", header=['count'])

# Monthly scoring
df['month'] = df['date_parsed'].dt.to_period("M")
score_map = {'Positive': 1, 'Neutral': 0, 'Negative': -1}
df['message_score'] = df['sentiment'].map(score_map)

monthly_scores = (
    df.groupby(['from','month'])['message_score']
      .sum()
      .reset_index()
      .rename(columns={'message_score':'monthly_score'})
)

monthly_scores.to_csv(out_dir / "monthly_employee_scores.csv", index=False)

# Ranking
def get_top_three(df_scores, top_n=3):
    months = sorted(df_scores['month'].unique())
    top_pos, top_neg = {}, {}

    for m in months:
        sub = df_scores[df_scores['month']==m]
        pos = (
            sub.sort_values(['monthly_score','from'], ascending=[False, True])
            .head(top_n)[['from','monthly_score']]
            .to_dict(orient='records')
        )
        neg = (
            sub.sort_values(['monthly_score','from'], ascending=[True, True])
            .head(top_n)[['from','monthly_score']]
            .to_dict(orient='records')
        )
        top_pos[str(m)] = pos
        top_neg[str(m)] = neg

    return top_pos, top_neg

top_pos, top_neg = get_top_three(monthly_scores)

with open(out_dir / "top_positive_employees.json","w") as f:
    json.dump(top_pos, f, indent=2)

with open(out_dir / "top_negative_employees.json","w") as f:
    json.dump(top_neg, f, indent=2)

# Flight risk (>= 4 negative messages in 30 days)
df_neg = df[df['sentiment']=='Negative'].copy().sort_values(['from','date_parsed'])
flight_risks = set()

for sender, g in df_neg.groupby('from'):
    dates = g['date_parsed'].sort_values().tolist()
    i = 0
    for j in range(len(dates)):
        while (dates[j] - dates[i]).days > 30:
            i += 1
        if (j - i + 1) >= 4:
            flight_risks.add(sender)
            break

pd.DataFrame({'flight_risk': sorted(list(flight_risks))}).to_csv(out_dir / "flight_risks.csv", index=False)

with open(out_dir / "flight_risks.txt","w") as f:
    for s in sorted(flight_risks):
        f.write(s + "\n")

# Regression modeling
agg = df.groupby(['from','month']).agg(
    message_count=('text','count'),
    avg_msg_len=('text', lambda x: np.mean([len(str(t)) for t in x])),
    avg_word_count=('text', lambda x: np.mean([len(str(t).split()) for t in x])),
    positive_count=('sentiment', lambda x: (x=='Positive').sum()),
    negative_count=('sentiment', lambda x: (x=='Negative').sum()),
    monthly_score=('message_score','sum')
).reset_index()

agg['neg_share'] = agg['negative_count'] / agg['message_count']
agg['pos_share'] = agg['positive_count'] / agg['message_count']

features = ['message_count','avg_msg_len','avg_word_count','neg_share','pos_share']
X = agg[features].fillna(0)
y = agg['monthly_score']

if len(agg) >= 10:
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2)
    lr = LinearRegression()
    lr.fit(X_train, y_train)
    y_pred = lr.predict(X_test)

    mse = mean_squared_error(y_test, y_pred)
    rmse = float(np.sqrt(mse))
    r2 = r2_score(y_test, y_pred)

    joblib.dump(lr, out_dir / "linear_regression_model.joblib")

    with open(out_dir / "regression_metrics.txt","w") as f:
        f.write(f"RMSE: {rmse}\nR2: {r2}\n")

    pd.DataFrame({'feature': features, 'coefficient': lr.coef_}) \
        .to_csv(out_dir / "regression_coefficients.csv", index=False)
else:
    with open(out_dir / "regression_metrics.txt","w") as f:
        f.write("Not enough data for regression\n")

# Visualizations
plt.figure(figsize=(6,4))
df['sentiment'].value_counts().plot(kind='bar')
plt.title("Sentiment Distribution")
plt.tight_layout()
plt.savefig(viz_dir / "sentiment_distribution.png")
plt.close()

try:
    monthly = df.groupby('month')['sentiment'].value_counts().unstack(fill_value=0)
    monthly.plot(kind='bar', stacked=True, figsize=(10,4))
    plt.title("Monthly Sentiment Counts")
    plt.tight_layout()
    plt.savefig(viz_dir / "monthly_sentiment_counts.png")
    plt.close()
except Exception:
    pass

# Summary
summary = {
    'total_messages': len(df),
    'unique_employees': df['from'].nunique(),
    'sentiment_counts': df['sentiment'].value_counts().to_dict(),
    'flight_risk_count': len(flight_risks)
}

with open(out_dir / "summary.json","w") as f:
    json.dump(summary, f, indent=2)

# Create submission ZIP
zip_path = ROOT / "YourName_AI-project-submission.zip"
with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as z:
    # include cleaned data
    if clean_path.exists():
        z.write(clean_path, arcname="data/clean_test.csv")

    # include outputs
    for root, dirs, files in os.walk(out_dir):
        for f in files:
            z.write(os.path.join(root,f), arcname=f"outputs/{f}")

    # include visualizations
    for root, dirs, files in os.walk(viz_dir):
        for f in files:
            z.write(os.path.join(root,f), arcname=f"visualizations/{f}")

print("\n✔ ANALYSIS COMPLETE!")
print("Outputs saved in: outputs/")
print("Visualizations saved in: visualizations/")
print("Submission ZIP created:", zip_path)
print("\nSample labeled rows:")
print(df[['subject','from','sentiment']].head(10).to_string(index=False))
