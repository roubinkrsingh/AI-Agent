# AI Chart Rendering System

Production-ready full-stack app that accepts Athena query result JSON, generates Recharts JSX with AWS Bedrock Claude Sonnet, validates and secures that JSX on the backend, and renders it dynamically in React with `react-jsx-parser`.

## Architecture

### Backend flow

Athena Result JSON  
→ normalize rows  
→ LLM prompt  
→ JSX generation  
→ static security scan  
→ Babel AST validation  
→ retry/repair if invalid  
→ JSON response

### Frontend flow

Backend response  
→ `react-jsx-parser`  
→ whitelisted Recharts components  
→ live chart render

## Project Structure

```text
.
├── backend
│   ├── app
│   │   ├── api/routes/chart.py
│   │   ├── core/config.py
│   │   ├── models/chart.py
│   │   ├── services/chart_generator.py
│   │   ├── services/llm.py
│   │   └── utils
│   │       ├── athena.py
│   │       ├── jsx_security.py
│   │       └── jsx_validator.py
│   ├── scripts/validate_jsx.mjs
│   ├── .env.example
│   ├── package.json
│   └── requirements.txt
├── frontend
│   ├── src
│   │   ├── api/chartApi.js
│   │   ├── components/DynamicChartRenderer.jsx
│   │   ├── data/samplePayload.js
│   │   ├── lib/rechartsComponents.js
│   │   └── pages/DashboardPage.jsx
│   ├── .env.example
│   └── package.json
└── examples
    ├── request.json
    └── response.json
```

## Backend Setup

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
npm install
cp .env.example .env
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Use Python 3.10 or newer for production Bedrock deployments. The local code remains Python 3.9-compatible, but current AWS SDK support is moving past 3.9.

### Backend environment variables

| Variable | Required | Description |
| --- | --- | --- |
| `AWS_ACCESS_KEY_ID` | Yes | AWS access key used to call Bedrock Runtime. |
| `AWS_SECRET_ACCESS_KEY` | Yes | AWS secret key used to call Bedrock Runtime. |
| `AWS_SESSION_TOKEN` | No | Optional session token for temporary AWS credentials. |
| `AWS_REGION` | Yes | AWS region where the Bedrock model is available. |
| `BEDROCK_MODEL_ID` | Yes | Bedrock model ID, such as a Claude Sonnet model. |
| `BEDROCK_MAX_TOKENS` | No | Maximum output tokens for the Bedrock response. Default `1200`. |
| `LLM_TEMPERATURE` | No | Sampling temperature. Default `0.1`. |
| `LLM_MAX_RETRIES` | No | Number of repair attempts after invalid JSX. Default `2`. |
| `BACKEND_CORS_ORIGINS` | No | Comma-separated allowed frontend origins, or `*` to allow all origins. Default `*`. |
| `NODE_BINARY` | No | Node executable used to run the Babel validator script. |

## Frontend Setup

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

### Frontend environment variables

| Variable | Required | Description |
| --- | --- | --- |
| `VITE_API_BASE_URL` | Yes | Backend base URL, usually `http://localhost:8000`. |

## API

### `POST /generate-chart`

Request body:

```json
{
  "title": "Sales by Country",
  "chartType": "bar",
  "athenaResult": {
    "rows": [
      { "country": "United States", "sales": 182400, "orders": 420 },
      { "country": "Germany", "sales": 132100, "orders": 365 },
      { "country": "India", "sales": 154300, "orders": 401 }
    ]
  }
}
```

Response body:

```json
{
  "title": "Sales by Country",
  "chartType": "bar",
  "jsx": "<ResponsiveContainer width=\"100%\" height={360}><BarChart data={data} margin={{ top: 16, right: 16, left: 0, bottom: 8 }}><CartesianGrid strokeDasharray=\"3 3\" /><XAxis dataKey=\"country\" /><YAxis /><Tooltip /><Legend /><Bar dataKey=\"sales\" fill=\"#0f766e\" radius={[8, 8, 0, 0]} /></BarChart></ResponsiveContainer>",
  "data": [
    { "country": "United States", "sales": 182400, "orders": 420 },
    { "country": "Germany", "sales": 132100, "orders": 365 },
    { "country": "India", "sales": 154300, "orders": 401 }
  ]
}
```

## Validation and Security

- The backend rejects unsafe JSX containing `fetch(`, `axios`, `onClick`, `onChange`, `<script`, `iframe`, `eval(`, `Function(`, or `dangerouslySetInnerHTML`.
- A Babel-based validator parses the returned JSX and rejects anything that is not a single JSX root element.
- Only the allowed Recharts components are accepted.
- JSX expressions are restricted to safe literals, object literals, array literals, unary numeric literals, and the `data` identifier.
- If validation fails, the backend asks the model to repair the JSX and retries until the configured retry limit is reached.

## Notes

- The backend accepts either a simple `rows` payload or an AWS Athena-style `ResultSet`.
- The LLM is instructed to return JSX only. The backend still strips code fences and validates every response defensively.
- The backend now uses native AWS Bedrock Runtime calls through `boto3` and signs requests with your AWS credentials.
- CORS now defaults to `*`. When `BACKEND_CORS_ORIGINS=*`, credentials are automatically disabled so browsers accept the wildcard policy.
- Make sure the AWS IAM identity behind your credentials has permission to invoke the configured Bedrock model.
