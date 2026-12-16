# InsightAI

### AI-powered adaptive analytics & predictive intelligence

InsightAI is an interactive analytics workspace that transforms uploaded tabular datasets into actionable insights through data cleaning, exploratory analysis, SQL, business intelligence, generative AI and time-series forecasting.

Built with Python and Streamlit, the application brings eight analytical workspaces together in a unified Royal Lavender & Indigo interface.


## 🚀 Live Application

[![Launch InsightAI](https://img.shields.io/badge/Launch-InsightAI-7C3AED?style=for-the-badge&logo=streamlit&logoColor=white)](https://insightai-by-shreya.streamlit.app/)

**Live Demo:** https://insightai-by-shreya.streamlit.app/

Explore InsightAI by uploading your own CSV or Excel dataset and accessing interactive analytics, data cleaning, business intelligence, SQL queries, AI-powered insights, and predictive forecasting.

> For demonstration purposes, use public or synthetic datasets. AI-generated insights should be independently verified.

## Features

| Workspace | Capabilities |
|---|---|
| Overview | CSV and Excel uploads, dataset summary and quality overview |
| Data Health Studio | Data profiling, cleaning, validation, missing-value handling and IQR outlier detection |
| Analytics Studio | Dynamic filters, chart building, descriptive statistics, correlation and supported retail KPIs with currency conversion |
| Business Intelligence | Custom metrics, group comparisons, targets and time trends; specialized retail analysis including RFM |
| SQL Playground | Read-only SQLite queries, schema exploration, schema-aware sample queries, visualization and CSV export |
| AI Assistant | Dataset-aware analytical questions, conversation history and downloadable chats |
| AI Insights Studio | Rule-based data quality and risk detection, analytical opportunities and five AI-generated report types |
| Forecasting Studio | Monthly numerical target predictions, model comparison, chronological holdout evaluation and forecast exports |

## Technology stack

- **Application:** Python 3.12, Streamlit
- **Data processing:** Pandas, NumPy, OpenPyXL
- **Database:** SQLite, SQL
- **Visualization:** Plotly
- **Forecasting:** NumPy, SciPy
- **Generative AI:** Groq API, configurable language model
- **Currency conversion:** Frankfurter reference exchange rates, manual-rate fallback
- **Interface:** CSS, HTML, JavaScript

## Architecture

```mermaid
flowchart TD
    A[CSV / Excel upload] --> B[Data ingestion and profiling]
    B --> C[Original dataset]
    B --> D[Data cleaning and validation]
    D --> E[Cleaned dataset]
    C --> F[Active dataset selection]
    E --> F
    F --> G[Analytics and business intelligence]
    F --> H[Read-only SQLite workspace]
    F --> I[Monthly time-series forecasting]
    F --> J[Calculated dataset summaries]
    J --> K[Consent-gated Groq API]
    K --> L[AI assistant and reports]
    G --> M[Interactive charts and exports]
    H --> M
    I --> M
    L --> M
```

## Multi-currency analytics

Users specify the dataset currency and enter a display currency. Monetary KPIs and supported analytics visualizations are converted using reference exchange rates or a manually supplied rate. Counts, ratios and percentages remain unchanged. Conversion does not modify the original dataset and is not transaction-date historical currency conversion.

## Forecasting methodology

Select a historical date field, numerical target and monthly aggregation (sum, mean, median, minimum or maximum). Survey datasets without suitable historical dates are not eligible.

InsightAI compares four models:

- Naive forecast
- Seasonal naive forecast
- Linear regression with seasonal features
- Additive Holt-Winters exponential smoothing

Monthly observations are split chronologically into training, validation and testing periods. Automatic model selection uses the lowest validation MAE. The selected model is refitted on training and validation data for holdout testing, then on all available history for future predictions. Evaluation includes MAE, RMSE and MAPE (excluding zero actual values).

Forecast horizons of 3, 6 and 12 months are supported. Forecasting requires at least 36 consecutive months of valid monthly observations. Forecasts are estimates, not guarantees; a single historical holdout provides limited evidence of future performance.

## Local setup

Clone this repository or download its source, then open a terminal in the project directory.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Create a local `.env` file to enable the optional AI features:

```dotenv
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b
```

Never commit real API keys. The non-AI analytical workspaces do not require a Groq key.

Start the application:

```powershell
python -m streamlit run app.py
```

## Project structure

```text
InsightAI/
|-- .streamlit/config.toml
|-- assets/
|   `-- styles.css
|-- modules/
|   |-- data_cleaning.py
|   |-- quality_page.py
|   |-- analytics.py
|   |-- analytics_page.py
|   |-- business_intelligence.py
|   |-- business_page.py
|   |-- database.py
|   |-- sql_page.py
|   |-- ai_engine.py
|   |-- ai_page.py
|   |-- ai_insights.py
|   |-- insights_page.py
|   |-- forecasting.py
|   |-- forecasting_page.py
|   `-- chart_theme.py
|-- app.py
|-- requirements.txt
|-- .gitignore
`-- README.md
```

## Uploading data

No dataset is bundled. Upload your own CSV or XLSX file in Overview (up to 100 MB). General profiling, cleaning, analytics, SQL, business intelligence and AI summaries support a range of tabular datasets. Retail-specific features require compatible columns and valid values.

| Feature | Expected columns |
|---|---|
| Retail analytics | Sales, Profit, Order ID, Customer ID, Order Date, Category, Region, Segment, Sub-Category |
| Business intelligence | Retail analytics columns plus shipping dates, shipping mode, discounts, quantities and other grouping fields |
| AI business insights | General dataset summaries; compatible retail fields enable specialized findings |
| Forecasting | Suitable historical date and numerical target; at least 36 consecutive months |

Use only data you have permission to process. Local development used the [Superstore Dataset](https://www.kaggle.com/datasets/vivek468/superstore-dataset-final), attributed by its Kaggle uploader to Tableau. The original dataset is not redistributed with this project.

## SQL workspace

The uploaded dataset is exposed as the SQLite table `dataset`. Column names are normalized to SQL-friendly identifiers. Use the schema viewer to inspect them. Queries are read-only, with execution and result-size limits.

```sql
SELECT * FROM dataset LIMIT 10;
```

## Privacy and limitations

- Core data processing runs within the application environment, which may be a hosted server rather than the user's device.
- External AI processing requires explicit consent. Questions, calculated summaries and limited conversation history may be sent to Groq. Aggregated data can still be confidential.
- Raw dataset rows are not intentionally transmitted by the AI engine. Avoid uploading sensitive data to public demos or entering confidential details into AI prompts.
- AI-generated findings should be verified against calculated analytics and SQL results.
- Risk indicators are heuristic and may overlap. They are not validated financial risk ratings.
- Exchange-rate availability and AI responses depend on external services.

## Author

**Meka Shreya** - B.Tech Computer Science and Engineering

Developed as a portfolio project demonstrating end-to-end data analytics, business intelligence, SQL, forecasting and generative AI integration.
