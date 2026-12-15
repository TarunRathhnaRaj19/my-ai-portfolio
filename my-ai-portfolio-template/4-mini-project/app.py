
import json
import streamlit as st
import pandas as pd
import os
import hashlib
from dotenv import load_dotenv
from groq import Groq

# ----------------------------------
# CONFIGURATION
# ----------------------------------

load_dotenv()

st.set_page_config(
    page_title="News Headline Categorizer",
    page_icon="📰",
    layout="wide"
)

st.title("📰 News Headline Categorizer")
st.subheader("AI Powered Daily News Brief")

MODEL = "openai/gpt-oss-120b"
BATCH_SIZE = 10

ALLOWED_CATEGORIES = [
    "Politics",
    "Business",
    "Tech",
    "Sports",
    "Science",
    "Entertainment",
    "Other"
]

REQUIRED_COLUMNS = [
    "headline_id",
    "published_at",
    "source",
    "headline",
    "snippet"
]

# ----------------------------------
# SESSION STATE
# ----------------------------------

defaults = {
    "categorized_df": None,
    "clickbait_df": None,
    "daily_brief_result": None,
    "daily_brief_rejected": 0,
    "uploaded_hash": None
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

# ----------------------------------
# GROQ CLIENT
# ----------------------------------

api_key = os.getenv("GROQ_API_KEY")

client = None

if api_key:
    client = Groq(api_key=api_key)

# ----------------------------------
# HELPER FUNCTIONS
# ----------------------------------

def is_rate_limit_error(error):
    return (
        "429" in str(error)
        or "rate limit" in str(error).lower()
    )


def get_ai_text(response):

    if not response.choices:
        raise ValueError("AI returned no response choices.")

    choice = response.choices[0]
    output = choice.message.content or ""

    if not output.strip():
        raise ValueError(
            "AI returned an empty response. "
            f"Finish reason: {choice.finish_reason}. "
            f"Usage: {response.usage}"
        )

    return output.strip()


def extract_json(text):

    if not text:
        raise ValueError("AI returned an empty response.")

    text = text.strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    decoder = json.JSONDecoder()

    for index, character in enumerate(text):

        if character == "{":

            try:
                result, _ = decoder.raw_decode(text[index:])
                return result

            except json.JSONDecodeError:
                continue

    raise ValueError("AI did not return valid JSON.")


# ----------------------------------
# NEWS CATEGORIZATION
# ----------------------------------

def categorize_batch(batch, client):

    news_records = batch[
        ["headline_id", "headline", "snippet"]
    ].to_dict(orient="records")

    prompt = f"""
Classify each news headline into exactly one category.

Allowed categories:
Politics, Business, Tech, Sports, Science,
Entertainment, Other.

Rules:
- Do not change headline IDs.
- Return one category for every headline.
- Do not add explanations.

Required format:
ID|Category

News:
{json.dumps(news_records, ensure_ascii=False)}
"""

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "user", "content": prompt}
        ],
        temperature=0,
        max_completion_tokens=1024
    )

    output = get_ai_text(response)

    results = {}

    for line in output.splitlines():

        parts = line.strip().split("|")

        if len(parts) != 2:
            continue

        headline_id = parts[0].strip()
        category = parts[1].strip()

        if category in ALLOWED_CATEGORIES:
            results[headline_id] = category

    return results


# ----------------------------------
# CLICKBAIT DETECTION
# ----------------------------------

def clickbait_batch(batch, client):

    news_records = batch[
        ["headline_id", "headline", "snippet"]
    ].to_dict(orient="records")

    prompt = f"""
Identify whether each headline uses clickbait language.

Return:
ID|Yes or No|Short reason

Rules:
- Yes means misleading, exaggerated or
  curiosity-driven wording.
- No means reasonably factual wording.
- Do not assume unusual news is clickbait.
- Keep reasons short.
- Do not change IDs.

News:
{json.dumps(news_records, ensure_ascii=False)}
"""

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "user", "content": prompt}
        ],
        temperature=0,
        max_completion_tokens=2048
    )

    output = get_ai_text(response)

    results = {}

    for line in output.splitlines():

        parts = line.strip().split("|", 2)

        if len(parts) != 3:
            continue

        headline_id = parts[0].strip()
        decision = parts[1].strip().capitalize()
        reason = parts[2].strip()

        if decision in ["Yes", "No"]:

            results[headline_id] = {
                "clickbait": decision,
                "reason": reason
            }

    return results


# ----------------------------------
# DAILY BRIEF - BATCH SUMMARY
# ----------------------------------

def summarize_news_batch(batch, client):

    news_records = batch[
        ["headline_id", "headline", "snippet"]
    ].fillna("").to_dict(orient="records")

    valid_ids = {
        str(record["headline_id"])
        for record in news_records
    }

    prompt = f"""
You are a neutral news summarization assistant.

Summarize the supplied news records.

STRICT RULES:

1. Consider every record in this batch.
2. Identify all distinct news topics.
3. Group only closely related news.
4. Do not combine unrelated events.
5. Use only supplied facts.
6. Never invent information.
7. Every sentence must have supporting headline IDs.
8. Preserve the original headline IDs exactly.
9. Include all relevant IDs for grouped stories.
10. Keep the summary concise.
11. Do not apply the final 200-word limit yet.
12. Return valid JSON only.

Required JSON:

{{
    "sentences": [
        {{
            "sentence": "Short factual summary.",
            "headline_ids": ["1", "2"]
        }}
    ]
}}

News records:

{json.dumps(news_records, ensure_ascii=False)}
"""

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "Summarize all supplied news records accurately. "
                    "Return only valid JSON."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0,
        max_completion_tokens=2048
    )

    result = extract_json(get_ai_text(response))

    if not isinstance(result, dict):
        raise ValueError("Invalid batch summary response.")

    sentences = result.get("sentences")

    if not isinstance(sentences, list):
        raise ValueError("Batch response has no sentences list.")

    verified = []

    for item in sentences:

        if not isinstance(item, dict):
            continue

        sentence = item.get("sentence")
        ids = item.get("headline_ids")

        if not isinstance(sentence, str) or not sentence.strip():
            continue

        if not isinstance(ids, list) or not ids:
            continue

        ids = list(dict.fromkeys(str(x) for x in ids))

        if not all(x in valid_ids for x in ids):
            continue

        verified.append({
            "sentence": sentence.strip(),
            "headline_ids": ids
        })

    if not verified:
        raise ValueError(
            "No valid sentences returned for a batch."
        )

    return verified


# ----------------------------------
# DAILY BRIEF - FINAL COMBINATION
# ----------------------------------

def generate_daily_brief(news_df, client, progress_callback=None):

    batch_summaries = []

    total_batches = (
        len(news_df) + BATCH_SIZE - 1
    ) // BATCH_SIZE

    # Process all records in batches

    for batch_number, start in enumerate(
        range(0, len(news_df), BATCH_SIZE),
        start=1
    ):

        batch = news_df.iloc[
            start:start + BATCH_SIZE
        ]

        summary = summarize_news_batch(
            batch,
            client
        )

        batch_summaries.extend(summary)

        if progress_callback:
            progress_callback(
                batch_number,
                total_batches
            )

    valid_ids = set(
        news_df["headline_id"].astype(str).tolist()
    )

    # Final combination prompt

    final_prompt = f"""
You are a professional neutral news editor.

Create one comprehensive daily news brief
from the supplied batch summaries.

STRICT RULES:

1. Consider every batch summary.
2. Cover all distinct news topics.
3. Combine similar topics where appropriate.
4. Do not combine unrelated stories.
5. Use only information in the supplied summaries.
6. Never invent facts.
7. Maximum 200 words in total.
8. Every sentence needs supporting headline IDs.
9. Preserve the supplied IDs exactly.
10. Include all relevant IDs supporting each sentence.
11. Do not include unsupported IDs.
12. Return JSON only.

Important:
- Cover topics from all batches, not just the first batch.
- Prefer concise sentences.
- Multiple IDs may support one sentence when they
  genuinely describe the same topic.
- Do not add IDs just to increase coverage.

Required JSON:

{{
    "sentences": [
        {{
            "sentence": "A concise factual news summary.",
            "headline_ids": ["1", "2"]
        }}
    ]
}}

Batch summaries:

{json.dumps(batch_summaries, ensure_ascii=False)}
"""

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "You combine news summaries accurately. "
                    "Return only valid JSON with the requested structure."
                )
            },
            {
                "role": "user",
                "content": final_prompt
            }
        ],
        temperature=0,
        max_completion_tokens=8192
    )

    result = extract_json(get_ai_text(response))

    if not isinstance(result, dict):
        raise ValueError("AI returned an invalid final JSON object.")

    sentences = result.get("sentences")

    if not isinstance(sentences, list):
        raise ValueError("Final response is missing sentences.")

    verified_sentences = []
    rejected_count = 0

    for item in sentences:

        if not isinstance(item, dict):
            rejected_count += 1
            continue

        sentence = item.get("sentence")
        headline_ids = item.get("headline_ids")

        if not isinstance(sentence, str) or not sentence.strip():
            rejected_count += 1
            continue

        if not isinstance(headline_ids, list) or not headline_ids:
            rejected_count += 1
            continue

        headline_ids = list(
            dict.fromkeys(str(x) for x in headline_ids)
        )

        if not all(x in valid_ids for x in headline_ids):
            rejected_count += 1
            continue

        verified_sentences.append({
            "sentence": sentence.strip(),
            "headline_ids": headline_ids
        })

    if not verified_sentences:
        raise ValueError("No valid final summary sentences returned.")

    # Enforce the 200-word limit

    while verified_sentences:

        total_words = sum(
            len(item["sentence"].split())
            for item in verified_sentences
        )

        if total_words <= 200:
            break

        verified_sentences.pop()
        rejected_count += 1

    if not verified_sentences:
        raise ValueError("Final summary exceeded the word limit.")

    return verified_sentences, rejected_count


# ----------------------------------
# CSV UPLOAD
# ----------------------------------

st.header("📂 Upload News Dataset")

uploaded_file = st.file_uploader(
    "Upload your CSV file",
    type=["csv"]
)

if uploaded_file is None:

    st.info("Please upload a CSV file to continue.")
    st.stop()

try:

    file_bytes = uploaded_file.getvalue()

    current_hash = hashlib.md5(file_bytes).hexdigest()

    if current_hash != st.session_state.uploaded_hash:

        st.session_state.categorized_df = None
        st.session_state.clickbait_df = None
        st.session_state.daily_brief_result = None
        st.session_state.daily_brief_rejected = 0

        st.session_state.uploaded_hash = current_hash

    df = pd.read_csv(uploaded_file)

except Exception as error:

    st.error(f"Unable to read CSV file: {error}")
    st.stop()


# ----------------------------------
# VALIDATE CSV
# ----------------------------------

missing_columns = [
    column for column in REQUIRED_COLUMNS
    if column not in df.columns
]

if missing_columns:

    st.error(
        "Missing required columns: "
        + ", ".join(missing_columns)
    )

    st.stop()

if df.empty:

    st.error("The uploaded CSV file is empty.")
    st.stop()

df = df[REQUIRED_COLUMNS].copy()

df["headline_id"] = df["headline_id"].astype(str)
df["headline"] = df["headline"].fillna("").astype(str)
df["snippet"] = df["snippet"].fillna("").astype(str)
df["source"] = df["source"].fillna("").astype(str)
df["published_at"] = df["published_at"].fillna("").astype(str)

df = df[
    df["headline"].str.strip() != ""
].copy()

if df.empty:

    st.error("No valid headlines found in the CSV.")
    st.stop()

before_count = len(df)

df = df.drop_duplicates(
    subset=["headline"],
    keep="first"
).reset_index(drop=True)

duplicate_count = before_count - len(df)


# ----------------------------------
# DATASET OVERVIEW
# ----------------------------------

st.header("📊 Dataset Overview")

col1, col2, col3 = st.columns(3)

col1.metric("Total Headlines", len(df))
col2.metric("Duplicates Removed", duplicate_count)
col3.metric("News Sources", df["source"].nunique())

st.subheader("Dataset Preview")

st.dataframe(
    df,
    use_container_width=True
)


# ----------------------------------
# DAILY NEWS BRIEF
# ----------------------------------

st.divider()

st.header("📰 Daily News Brief")

if not client:

    st.error(
        "Groq API key not found. "
        "Please check your .env file."
    )

else:

    if st.button(
        "Generate Daily Brief",
        use_container_width=True
    ):

        st.session_state.daily_brief_result = None
        st.session_state.daily_brief_rejected = 0

        try:

            progress_bar = st.progress(0)
            status_text = st.empty()

            def update_progress(current, total):

                progress_bar.progress(
                    current / (total + 1)
                )

                status_text.write(
                    f"Processing batch {current} of {total}..."
                )

            with st.spinner("Generating complete daily news brief..."):

                brief, rejected = generate_daily_brief(
                    df,
                    client,
                    update_progress
                )

                progress_bar.progress(1.0)
                status_text.write("Daily Brief completed!")

                st.session_state.daily_brief_result = brief
                st.session_state.daily_brief_rejected = rejected

        except Exception as error:

            if is_rate_limit_error(error):

                st.error(
                    "Groq API rate limit reached. "
                    "Please wait until the limit resets."
                )

            else:

                st.error(f"Daily brief error: {error}")

    if st.session_state.daily_brief_result:

        st.success("Daily News Brief Generated Successfully!")

        total_words = 0
        covered_ids = set()

        for index, item in enumerate(
            st.session_state.daily_brief_result,
            start=1
        ):

            st.write(
                f"**{index}. {item['sentence']}**"
            )

            st.caption(
                "Source Headline IDs: "
                + ", ".join(item["headline_ids"])
            )

            total_words += len(item["sentence"].split())

            covered_ids.update(item["headline_ids"])

        st.caption(f"Word Count: {total_words}/200")

        st.caption(
            f"Referenced Headlines: {len(covered_ids)} / {len(df)}"
        )

        if st.session_state.daily_brief_rejected > 0:

            st.warning(
                f"{st.session_state.daily_brief_rejected} "
                "invalid or unsupported AI sentence(s) were excluded."
            )


# ----------------------------------
# AI CATEGORIZATION
# ----------------------------------

st.divider()

st.header("🏷️ AI News Categorization")

if not client:

    st.warning("Add your Groq API key to enable AI categorization.")

else:

    if st.button(
        "Categorize News Headlines",
        use_container_width=True
    ):

        categorized_results = {}

        try:

            with st.spinner("Categorizing news headlines..."):

                for start in range(0, len(df), BATCH_SIZE):

                    batch = df.iloc[
                        start:start + BATCH_SIZE
                    ]

                    results = categorize_batch(
                        batch,
                        client
                    )

                    categorized_results.update(results)

            result_df = df.copy()

            result_df["category"] = (
                result_df["headline_id"]
                .map(categorized_results)
                .fillna("Other")
            )

            st.session_state.categorized_df = result_df

            st.success("News categorization completed!")

        except Exception as error:

            if is_rate_limit_error(error):

                st.error(
                    "Groq API rate limit reached. "
                    "Please wait until the limit resets."
                )

            else:

                st.error(f"Categorization error: {error}")


if st.session_state.categorized_df is not None:

    result_df = st.session_state.categorized_df

    st.subheader("Categorized News")

    st.dataframe(
        result_df,
        use_container_width=True
    )

    st.subheader("Category Statistics")

    category_counts = (
        result_df["category"]
        .value_counts()
        .reindex(ALLOWED_CATEGORIES, fill_value=0)
    )

    st.bar_chart(category_counts)

    st.subheader("Filter by Category")

    selected_category = st.selectbox(
        "Choose a category",
        ["All"] + ALLOWED_CATEGORIES
    )

    if selected_category == "All":

        filtered_df = result_df

    else:

        filtered_df = result_df[
            result_df["category"] == selected_category
        ]

    st.dataframe(
        filtered_df,
        use_container_width=True
    )


# ----------------------------------
# CLICKBAIT DETECTION
# ----------------------------------

st.divider()

st.header("🎯 Clickbait Detection")

if not client:

    st.warning("Add your Groq API key to enable clickbait detection.")

else:

    if st.button(
        "Detect Clickbait Headlines",
        use_container_width=True
    ):

        clickbait_results = {}

        try:

            with st.spinner("Checking headlines for clickbait..."):

                for start in range(0, len(df), BATCH_SIZE):

                    batch = df.iloc[
                        start:start + BATCH_SIZE
                    ]

                    results = clickbait_batch(
                        batch,
                        client
                    )

                    clickbait_results.update(results)

            clickbait_df = df.copy()

            clickbait_df["clickbait"] = (
                clickbait_df["headline_id"]
                .map(
                    lambda x: clickbait_results.get(
                        str(x), {}
                    ).get("clickbait", "Not Checked")
                )
            )

            clickbait_df["reason"] = (
                clickbait_df["headline_id"]
                .map(
                    lambda x: clickbait_results.get(
                        str(x), {}
                    ).get("reason", "")
                )
            )

            st.session_state.clickbait_df = clickbait_df

            st.success("Clickbait detection completed!")

        except Exception as error:

            if is_rate_limit_error(error):

                st.error(
                    "Groq API rate limit reached. "
                    "Please wait until the limit resets."
                )

            else:

                st.error(f"Clickbait detection error: {error}")


if st.session_state.clickbait_df is not None:

    st.subheader("Clickbait Results")

    st.dataframe(
        st.session_state.clickbait_df,
        use_container_width=True
    )

    clickbait_counts = (
        st.session_state.clickbait_df["clickbait"]
        .value_counts()
    )

    st.subheader("Clickbait Statistics")

    st.bar_chart(clickbait_counts)


# ----------------------------------
# FOOTER
# ----------------------------------

st.divider()

st.caption(
    "News Headline Categorizer | AI Powered Daily News Brief"
)
