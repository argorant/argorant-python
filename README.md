# argorant

Python client and agent tools for [Argorant](https://argorant.com). Give your LangChain or CrewAI agents company lookup, people search, work email finding and email checking, backed by the Argorant API.

## Tools

| Tool | What it does | API |
|---|---|---|
| `argorant_lookup_company` | Firmographics for one company: name, description, industry, size, revenue band, location | `GET /api/v1/companies/lookup` |
| `argorant_company_people` | People at a company, filtered by title, seniority, department or country | `GET /api/v1/companies/{domain}/people` |
| `argorant_find_email` | Work email of a person from their name and the company domain, with status and confidence | `POST /api/v1/email-finder/find` |
| `argorant_check_email` | Checks whether one address is deliverable | `POST /api/v1/verifications/single` |
| `argorant_account` | Plan, available credits and limits of your account | `GET /api/v1/account` |

## Install

```bash
pip install "argorant[langchain]"   # LangChain tools
pip install "argorant[crewai]"      # CrewAI tools
pip install argorant                # plain API client only
```

## Setup

Create an API key at [app.argorant.com/profile](https://app.argorant.com/profile) and export it:

```bash
export ARGORANT_API_KEY="ag_live_..."
```

Every client and tool reads the key from `ARGORANT_API_KEY`. You can also pass `api_key=` to `ArgorantClient`.

## LangChain

```python
from langchain.agents import create_agent
from argorant.langchain import ArgorantToolkit

tools = ArgorantToolkit().get_tools()

agent = create_agent("anthropic:claude-sonnet-5-5", tools=tools)
result = agent.invoke({
    "messages": [{"role": "user", "content": "Find the head of sales at HubSpot and get their work email."}]
})
print(result["messages"][-1].content)
```

Single tools work on their own:

```python
from argorant.langchain import ArgorantFindEmailTool

finder = ArgorantFindEmailTool()
print(finder.invoke({"domain": "amazon.com", "first_name": "Jane", "last_name": "Doe"}))
```

Available classes: `ArgorantToolkit`, `ArgorantLookupCompanyTool`, `ArgorantCompanyPeopleTool`, `ArgorantFindEmailTool`, `ArgorantCheckEmailTool`, `ArgorantAccountTool`.

API errors (wrong key, missing credits, invalid input) come back to the agent as a readable tool message instead of crashing the run.

## CrewAI

```python
from crewai import Agent, Crew, Task
from argorant.crewai import argorant_tools

researcher = Agent(
    role="Prospect researcher",
    goal="Find decision makers and their work emails",
    backstory="You build clean prospect lists for the sales team.",
    tools=argorant_tools(),
)

task = Task(
    description="Look up shopify.com, list three VPs in Sales and find their work emails.",
    expected_output="A table with name, title and email.",
    agent=researcher,
)

print(Crew(agents=[researcher], tasks=[task]).kickoff())
```

## Plain client

```python
from argorant import ArgorantClient

with ArgorantClient() as client:
    company = client.lookup_company("shopify.com")
    people = client.company_people("shopify.com", seniority="VP", departments="Sales", limit=5)
    found = client.find_email("shopify.com", name="Jane Doe")
    check = client.check_email("jane.doe@shopify.com")
    account = client.account()
```

Errors raise `argorant.ArgorantError` with `status_code`, `code`, `details` and `request_id`.

## MCP alternative

Argorant also runs a hosted MCP server at `https://mcp.argorant.com/mcp`. With [langchain-mcp-adapters](https://github.com/langchain-ai/langchain-mcp-adapters) you can load its tools through `MultiServerMCPClient`:

```python
import os
from langchain_mcp_adapters.client import MultiServerMCPClient

client = MultiServerMCPClient({
    "argorant": {
        "transport": "streamable_http",
        "url": "https://mcp.argorant.com/mcp",
        "headers": {"Authorization": f"Bearer {os.environ['ARGORANT_API_KEY']}"},
    }
})
tools = await client.get_tools()
```

Use this package when you want typed tools without an MCP connection; use the MCP server when your stack already speaks MCP.

## Development

```bash
pip install -e ".[langchain,crewai,test]"
pytest
python -m build
```

Tests use mocked HTTP responses and never call the live API.

## License

MIT
