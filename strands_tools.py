from strands.tools import tool
from typing import Optional
import httpx
import json
import os

# Define the FastAPI Solver URL
FASTAPI_URL = "http://localhost:8000/launch_network"

# The docstring is critical—it tells the Ollama LLM how to use the tool
# #Decorator that transforms a Python function into a Strands tool. And The the first comments after method definition, is treated as a tool dcoumentations or as DocString. The agent receives the docstring as tool documentation
@tool 
def logistics_solver(objective: str = 'Total Cost', 
                    max_delivery_time: Optional[float] = None,
                    max_vehicles_per_warehouse: Optional[int] = None,
                    min_service_coverage: Optional[float] = None) -> str:
    """
    Runs Mixed-Integer Programming to optimize delivery network: warehouse locations, 
    zone assignments, and vehicle fleet sizing.
    
    Purpose: Decides which warehouses to open, assigns delivery zones to warehouses, 
    and determines optimal fleet size to optimize logistics objectives under constraints.
    
    INPUT PARAMETERS:
    - objective (str): MUST be one of: 'Total Cost', 'Delivery Time', 'Fleet Utilization', 'Service Coverage'.
    - max_delivery_time (float, optional): Maximum acceptable delivery time in hours (e.g., 2.0 for 2-hour limit).
    - max_vehicles_per_warehouse (int, optional): Maximum number of vehicles per warehouse.
    - min_service_coverage (float, optional): Minimum percentage of zones to serve (0.0-1.0, e.g., 0.9 for 90%).
      
    OUTPUT JSON FIELDS (Crucial for Analysis):
    - scenario_name: Name of the run (e.g., 'Total Cost Optimization').
    - output_results: Dictionary containing key performance indicators:
        - warehouse_opening: Dict of which warehouses are opened {"Urban-1": 1, "Suburban-2": 0}.
        - zone_assignments: Dict of zone-to-warehouse assignments {"Zone-A": "Urban-1"}.
        - vehicle_allocation: Dict of vehicles per warehouse {"Urban-1": 3}.
        - total_cost: Total network cost in Euros (fixed + variable costs).
        - avg_delivery_time: Average delivery time across all served zones (hours).
        - service_coverage: Percentage of zones served (0.0-1.0).
        - is_feasible: True if all constraints were satisfied, False otherwise.

    SCENARIO GUIDANCE (LLM Reasoning):
    1. SIMPLE RUNS (Type 1): Call once with requested objective.
       Examples: "Minimize delivery cost", "Fastest delivery network", "Maximize coverage"
    
    2. COMPARATIVE STUDIES (Type 2): Call sequentially for different objectives and compare results.
       Examples: "Compare cost vs time optimization", "Show trade-off between cost and coverage"
       - Call logistics_solver(objective="Total Cost")
       - Call logistics_solver(objective="Delivery Time") 
       - Compare total_cost vs avg_delivery_time in final report
    
    3. CONSTRAINT-BASED (Type 3 - Iteration): For constrained optimization questions.
       Examples: "Best coverage within 2-hour delivery", "Minimum cost for 90% coverage"
       - Use constraint parameters (max_delivery_time, min_service_coverage)
       - If infeasible, try relaxing constraints iteratively
       - Report best feasible solution found
    """
    
    payload = {
        "objective": objective,
        "max_delivery_time": max_delivery_time,
        "max_vehicles_per_warehouse": max_vehicles_per_warehouse,
        "min_service_coverage": min_service_coverage
    }

    try:
        response = httpx.post(FASTAPI_URL, json=payload, timeout=90)
        response.raise_for_status()
        
        # Return the JSON string for the Agent to interpret
        return json.dumps(response.json(), indent=2)
        
    except httpx.HTTPStatusError as e:
        return f"TOOL ERROR: Solver API failed (Status: {e.response.status_code}). Check your input constraints or objectives. Details: {e.response.text}"
    except httpx.RequestError as e:
        return f"TOOL ERROR: Could not connect to the FastAPI Solver at {FASTAPI_URL}. Is the solver running? Error: {e}"