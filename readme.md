# Introduction

This architecture utilizes AWS Strands' model-driven approach, relying on the Ollama LLM's strong reasoning (guided by a detailed System Prompt and Tool Docstring) to orchestrate all three types of scenarios: single runs, comparative studies, and constraint-based iterations.

**When you ask** "compare cost optimized with fastest delivery scenario". 
* The agent calls logistics_solver(objective="Total Cost") first
* Then calls logistics_solver(objective="Delivery Time")
* Compares the results and generates a report

**The tool's key capabilities:**
* Simple runs: Single optimization with one objective (cost, time, coverage, fleet utilization)
* Comparative studies: Multiple runs to compare different objectives
* Constraint-based iteration: Adjusting parameters to meet delivery time/coverage/fleet limits

## Chat with Optimization Agent
<img src="./Chatbot_Image.png" alt="Local File in Working Folder" width="500" />

## Top level Architectural Diagram
<img src="./Architecture.png" alt="Local File in Working Folder" width="1000" />

## The Technology Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **UI** | Streamlit | Chat interface for user queries |
| **Agent Framework** | Strands | LLM agent orchestration |
| **LLM** | Llama 3.1 8B (Ollama) | Natural language understanding & reasoning |
| **Tool Integration** | Custom `@tool` decorator | HTTP client to solver API |
| **API Layer** | FastAPI | RESTful interface to OR model |
| **Modeling** | Pyomo | Mathematical optimization modeling |
| **Solver** | HiGHS | High-performance MILP solver |
| **Validation** | Pydantic | Type-safe data contracts |

---

## ⚠️ Important: Cost Optimization Best Practices

**DO NOT ask for pure cost minimization without service requirements!**

❌ **Avoid these questions:**
- "Optimize for minimum cost"
- "Find the cheapest solution"
- "Minimize total cost"

**Why?** The optimal solution for pure cost minimization is to serve NO zones (cost = 0), which is not useful.

✅ **Use these better questions instead:**

### **Scenario 1: Cost Minimization with Service Requirement**
- "Minimize cost while serving at least 50% of zones"
- "Find cheapest solution that covers 80% of delivery zones"
- "What's the minimum cost to serve 15 out of 20 zones?"

### **Scenario 2: Cost-Constrained Optimization**
- "What is the Best service coverage within €2M budget"
- "Maximize zones served with €1.5M cost limit"
- "What can we achieve with limited budget of €3M?"

### **Scenario 2: Maximize Service Coverage**
- "Maximize our service coverage"
- "What's the maximum number of zones we can serve?"
- "Achieve highest possible coverage with available resources"

### **Scenario 3: Delivery Time Optimization (with Service Requirement)**
- "Minimize delivery time while serving at least 80% of zones"
- "Fastest delivery network that covers 80% of areas"
- "Optimize speed with minimum 80% service coverage"

### **Scenario 4: Fleet Optimization (with Service Requirement)**
- "Minimize fleet size while serving at least 70% of zones"
- "Most efficient vehicle allocation for 70% coverage"
- "Reduce fleet costs while maintaining 70% service level"

### **Scenario 5: Service-First with Cost Awareness**
- "Serve all zones at minimum cost"
- "100% coverage with lowest possible cost"
- "Full service delivery at optimal cost"

## User Scenarios

### **Type 1: Simple Single-Objective Optimization**
Ask for one specific optimization goal:

**Cost Optimization (with service requirements):**
- "Minimize cost while serving at least 70% of zones"
- "Cheapest way to cover 90% of delivery areas"
- "Cost-effective configuration for 80% service coverage"

**Speed Optimization:**
- "Design the fastest delivery network possible"
- "Minimize delivery times across all zones"
- "What configuration gives us the quickest deliveries?"

**Coverage Optimization:**
- "Maximize our service coverage"
- "How many zones can we serve optimally?"
- "What's the best coverage we can achieve?"

**Fleet Efficiency:**
- "Optimize for maximum fleet utilization"
- "What's the most efficient vehicle allocation?"

### **Type 2: Comparative Studies**
Compare different optimization strategies:

**Cost vs Speed Trade-offs:**
- "Compare cost-optimized (70% coverage) vs time-optimized delivery networks"
- "Show me the trade-off between cost and delivery speed"
- "What's the difference between our cheapest (with service) and fastest options?"

**Cost vs Coverage Analysis:**
- "Compare minimum cost (50% coverage) vs maximum coverage scenarios"
- "What does it cost to increase our service coverage from 60% to 90%?"
- "Show cost vs coverage trade-offs"

**Multi-Objective Comparisons:**
- "Compare all four optimization objectives"
- "Show me cost (with 60% coverage), time, coverage, and fleet efficiency side by side"
- "What are the trade-offs between different strategies?"

### **Type 3: Constraint-Based Optimization**
Find optimal solutions within specific limits:

**Time-Constrained Optimization:**
- "What's the best coverage within 2-hour delivery guarantee?"
- "Minimize cost while keeping delivery under 90 minutes and serving 60% of zones"
- "Find cheapest solution with max 1.5-hour delivery time"

**Coverage-Constrained Optimization:**
- "Minimize cost while serving at least 90% of zones"
- "What's the fastest delivery for 95% coverage requirement?"
- "Find minimum cost that serves 18 out of 20 zones"

**Fleet-Constrained Optimization:**
- "Best solution with maximum 3 vehicles per warehouse"
- "Optimize coverage with fleet size limit of 15 total vehicles"
- "What's achievable with 2 vehicles per location max?"

**Budget-Constrained Scenarios:**
- "Best delivery network within €3M budget"
- "Maximum coverage for €2.5M investment"
- "What can we achieve with limited budget?"


## 🤖 How the Agent Handles Your Questions

The logistics agent automatically determines the scenario type and calls the optimization solver accordingly:

* **"Simple Questions"** → Single solver call
* **"Compare X vs Y"** → Multiple solver calls + comparison analysis
* **"Best X within Y constraint"** → Constraint-based solver call
* **"What if we change Z?"** → Iterative constraint testing


## 🚀 How to Run the Setup
1. **Initialize the conda environment for Agents related installations**
```Bash
conda activate agents 
```
You can choose to have your own virtual environment. I have setup a personal conda environment with all supporting library for my usage. 
### Install Dependencies:
```Bash
pip install -r requirements.txt
```

2.  **Start Ollama:**
```bash
ollama serve
# And pull the model if you haven't:
# ollama pull llama3.1:8b-instruct-q6_K
```

3.  **Start the FastAPI Solver (The Engine):**
```bash
uvicorn app.solver_service:app --reload --port 8000
```
4.  **Start the Streamlit UI (The Chat Interface):**
```bash
streamlit run streamlit_app.py
```