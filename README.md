# AI Alerts Generator

This project generates suspicious transaction alerts using AI agents and the Model Context Protocol (MCP). It simulates a financial environment with realistic random data and uses LLMs to define and detect suspicious patterns based on user-defined scenarios.

## System Workflow

1. **Frontend**: User submits a suspicious scenario (e.g., "users whose monthly transaction is 5x their income").
2. **AI Agent (LLM)**: Generates a SQL query based on the scenario, explains it, and asks for approval.
3. **Backend (Python/Flask)**: Receives the approved query and fetches results from the database.
4. **Analysis**: The LLM analyzes the results and adds comments explaining why each user or account was flagged.
5. **Output**: Frontend displays the results and allows for Excel download.

## Project Structure

- `**data_generation/`**: Python scripts using `Faker` to generate realistic synthetic data (users, transactions, accounts).
- `**database/**`: SQL schema definitions (`schema.sql`) and data loading scripts (`insert_data.py`).
- `**frontend/**`: Web interface for submitting scenarios and viewing alerts.
- `**mcp_server/**`: MCP server integration for LLM-driven alert scenarios.

## Setup & Installation

### 1. Data Generation

- Navigate to the `data_generation/` folder.
- Run the generation script to create synthetic data for the system.

### 2. Database Setup

- **Schema**: The SQL schema is located in `database/schema.sql` (PostgreSQL).
- **Data Loading**: Use `database/insert_data.py` to load the generated data into your PostgreSQL database.
- **Configuration**: Update your database connection settings in `insert_data.py` or use environment variables.

### 3. Docker Compose

This project uses Docker Compose to orchestrate the application services.

```bash
docker compose up --build
```

- **db**: Uses the official PostgreSQL image.
- **mcp_server**: Builds from the local Dockerfile and installs Python dependencies from `requirements.txt`.

### 4. Configuration

Create a `.env` file in the project root directory to manage your secrets and configuration. This ensures sensitive information is not hardcoded.

Add the following variables to your `.env` file:

```env
# Database Configuration
PGDATABASE=accounts
PGUSER=postgres
PGPASSWORD=password
PGHOST=localhost
PGPORT=5432

# LLM Provider (OpenRouter)
OPENROUTER_API_KEY=sk-or-v1-...
# Optional model override (default: openai/gpt-5.6-sol)
# OPENROUTER_MODEL=openai/gpt-5.6-sol
```

## Suspicious Report Generation

Reports are generated dynamically based on natural language scenarios. The AI agent translates these scenarios into SQL, retrieves the data, and annotates it with reasoning.



docker compose up --build mcp_server frontend

docker compose up mcp_server frontend