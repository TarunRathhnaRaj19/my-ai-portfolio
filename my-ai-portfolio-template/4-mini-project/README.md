# AI-57 – News Headline Categorizer & Daily Brief

## 1. Project Overview

The News Headline Categorizer & Daily Brief is an AI-powered web application developed using Streamlit, Groq API, and Pandas.

The application analyses news headlines, categorizes them into different topics, detects clickbait headlines, and generates a neutral daily news brief.

## 2. Objectives

- To categorize news headlines automatically.
- To generate a short daily news summary.
- To identify clickbait-style headlines.
- To display news statistics using charts.
- To provide category-based filtering.

## 3. Technologies Used

- Python
- Streamlit
- Groq API
- Pandas
- JSON
- Python-dotenv

## 4. Dataset

The project uses a sample dataset containing 120 synthetic news headline records.

Dataset columns:

- headline_id
- published_at
- source
- headline
- snippet

The dataset is stored in the `data` folder.

## 5. Main Features

### CSV Upload
Users can upload a CSV file. The application validates the required columns and displays a preview.

### News Categorization
Headlines are categorized into:

- Politics
- Business
- Tech
- Sports
- Science
- Entertainment
- Other

### Daily Brief
The application generates a neutral daily news brief with source headline IDs.

### Clickbait Detection
The application identifies clickbait-style headlines and provides a short explanation.

### News Statistics
Pandas calculates category counts and displays statistics. Users can filter headlines by category.

## 6. AI Workflow

1. User uploads the CSV dataset.
2. Pandas validates and cleans the data.
3. Duplicate headlines are removed.
4. Selected headline information is sent to the Groq API.
5. The AI categorizes headlines and detects clickbait.
6. The AI generates a neutral daily brief.
7. Results are displayed in the Streamlit application.

## 7. AI Model

Model used: `openai/gpt-oss-120b`

API Provider: Groq

## 8. Prompt Management

The prompts used in this project are maintained separately in the `prompts` folder.

- daily_brief_prompt.txt
- categorization_prompt.txt
- clickbait_prompt.txt

## 9. Testing

The application is tested for CSV validation, duplicate removal, news categorization, category filtering, clickbait detection, and daily brief generation.

Detailed test results are maintained in `test-log.md`.

## 10. Responsible AI

- The daily brief uses neutral language.
- Source headline IDs are included for traceability.
- Unsupported information should not be added.
- Synthetic sample data is used for demonstration.
- API keys are stored in environment variables and are not included in the repository.

## 11. Project Structure

```text
News_Headline_Project/
│
├── app.py
├── requirements.txt
├── README.md
├── test-log.md
├── .env.example
│
├── data/
│   └── headlines_sample_120.csv
│
└── prompts/
    ├── daily_brief_prompt.txt
    ├── categorization_prompt.txt
    └── clickbait_prompt.txt
```

## 12. Conclusion

The News Headline Categorizer & Daily Brief demonstrates how AI and data processing can be combined to organize news headlines, identify clickbait, and generate concise daily news summaries through an interactive web application.

## 13. Deployment

GitHub Repository: To be added.

Streamlit Cloud Application: To be added.
