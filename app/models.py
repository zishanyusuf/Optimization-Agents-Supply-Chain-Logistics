from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List

# --- Input Model (The contract for the Agent) ---
class LaunchParamsNetwork(BaseModel):
    """
    Parameters for the Logistics Network Optimization solver.
    This structure is validated by FastAPI and defined in the Strands tool docstring.
    """
    objective: Optional[str] = Field(
        'Total Cost', 
        description="Optimization objective. One of: 'Total Cost', 'Delivery Time', 'Fleet Utilization', 'Service Coverage'."
    )
    max_delivery_time: Optional[float] = Field(None, description="Maximum acceptable delivery time in hours. Set None to ignore.")
    max_vehicles_per_warehouse: Optional[int] = Field(None, description="Maximum number of vehicles per warehouse. Set None to ignore.")
    min_service_coverage: Optional[float] = Field(None, description="Minimum service coverage (0.0-1.0). Set None to ignore.")

# --- Output Model (What the Agent interprets) ---
class OutputResults(BaseModel):
    warehouse_opening: Dict[str, Any]
    zone_assignments: Dict[str, Any]
    vehicle_allocation: Dict[str, Any]
    total_cost: float
    avg_delivery_time: float
    service_coverage: float
    is_feasible: bool = True # Flag for the Agent to check feasibility
    
class SolverResponse(BaseModel):
    """The full payload returned by the FastAPI endpoint."""
    input_params: LaunchParamsNetwork
    output_results: OutputResults
    scenario_name: str