# Brand Sentiment Monitor

This project is a Jupyter Notebook-based tool for brand sentiment analysis that transforms social media chatter into actionable insights. It provides sentiment trend analysis, risk identification, and generates detailed executive summaries using the Gemini API. This tool was featured in a presentation at PyCon Africa.

## Features

- **Sentiment Analysis**: Classifies social media data into Positive, Negative, or Neutral sentiments.
- **Data Visualization**: Generates visualizations for sentiment trends and word clouds for negative keywords.
- **Dynamic Executive Summaries**: Utilizes the Gemini API to create in-depth executive summaries with risk scorecards, crisis velocity analysis, and strategic recommendations.
- **Flexible Data Upload**: Supports data ingestion from CSV, JSON, and JSONL files.

## How to Use

1.  **Environment Setup**: This notebook is designed to be run in a Google Colab environment.
2.  **API Key Management**: You will need a Google API key. Store it in a Google Colab secret named `GOOGLE_API_KEY_1`. The notebook accesses the key using `userdata.get('GOOGLE_API_KEY_1')`.
3.  **Upload Data**: Run the notebook and upload your social media data in CSV, JSON, or JSONL format.
4.  **Run Analysis**: Execute the cells sequentially to perform the sentiment analysis and generate the executive summary.

## Data Scraping

The data used for the PyCon Africa demo was scraped from social media platforms like TikTok, Instagram, and X (formerly Twitter) using Apify actors. You can use these or similar tools to gather data for analysis. For more context on the presentation, please reference the PDF attached to this repository.

## Dependencies

The following libraries are required. They are installed in the notebook using `pip`:

-   `pandas`
-   `numpy`
-   `matplotlib`
-   `scikit-learn`
-   `wordcloud`
-   `google-generativeai`
-   `textblob`
-   `google-api-python-client`