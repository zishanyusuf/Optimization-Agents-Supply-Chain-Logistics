from fastapi import FastAPI, HTTPException
from app.models import LaunchParamsNetwork, SolverResponse, OutputResults
from typing import Any
import pyomo.environ as pyo
import time

app = FastAPI(title="Logistics Network Optimization Solver")

# --- Logistics Network Optimization Solver ---
def solve_optimization_problem(received_params: LaunchParamsNetwork) -> OutputResults:
    """
    Real MILP solver using Pyomo + HiGHS for logistics network optimization.
    """
    model = pyo.ConcreteModel()
    
    # Data
    warehouses = ['Urban-1', 'Urban-2', 'Suburban-1', 'Suburban-2', 'Industrial-1']
    zones = [f'Zone-{i}' for i in range(1, 21)]  # 20 delivery zones
    
    # Warehouse data: fixed_cost, capacity, base_delivery_time
    warehouse_data = {
        'Urban-1': {'fixed': 800000, 'capacity': 15000, 'base_time': 0.8},
        'Urban-2': {'fixed': 850000, 'capacity': 12000, 'base_time': 0.9},
        'Suburban-1': {'fixed': 600000, 'capacity': 18000, 'base_time': 1.2},
        'Suburban-2': {'fixed': 650000, 'capacity': 16000, 'base_time': 1.1},
        'Industrial-1': {'fixed': 500000, 'capacity': 25000, 'base_time': 1.8}
    }
    
    # Zone demand and delivery time matrix (simplified)
    zone_demand = {f'Zone-{i}': 800 + i*50 for i in range(1, 21)}
    delivery_times = {(w, z): warehouse_data[w]['base_time'] + 0.1*(hash(z) % 10) 
                     for w in warehouses for z in zones}
    
    # Variables
    model.y = pyo.Var(warehouses, domain=pyo.Binary)  # Warehouse opening
    model.x = pyo.Var(warehouses, zones, domain=pyo.Binary)  # Zone assignments
    model.v = pyo.Var(warehouses, domain=pyo.NonNegativeIntegers, bounds=(0, 10))  # Vehicles per warehouse
    
    # Objective based on parameter
    if received_params.objective == 'Total Cost':
        model.obj = pyo.Objective(
            expr=sum(warehouse_data[w]['fixed'] * model.y[w] for w in warehouses) +
                 sum(50000 * model.v[w] for w in warehouses) +  # Vehicle costs
                 sum(delivery_times[w,z] * zone_demand[z] * 2 * model.x[w,z] for w in warehouses for z in zones),
            sense=pyo.minimize
        )
    elif received_params.objective == 'Delivery Time':
        model.obj = pyo.Objective(
            expr=sum(delivery_times[w,z] * model.x[w,z] for w in warehouses for z in zones),
            sense=pyo.minimize
        )
    elif received_params.objective == 'Fleet Utilization':
        model.obj = pyo.Objective(
            expr=sum(model.v[w] for w in warehouses),
            sense=pyo.minimize
        )
    else:  # Service Coverage
        model.obj = pyo.Objective(
            expr=sum(model.x[w,z] for w in warehouses for z in zones),
            sense=pyo.maximize
        )
    
    # Constraints
    # Each zone assigned to at most one warehouse
    for z in zones:
        model.add_component(f'assign_{z}', 
            pyo.Constraint(expr=sum(model.x[w,z] for w in warehouses) <= 1))
    
    # Warehouse capacity constraints
    for w in warehouses:
        model.add_component(f'capacity_{w}',
            pyo.Constraint(expr=sum(zone_demand[z] * model.x[w,z] for z in zones) <= 
                              warehouse_data[w]['capacity'] * model.y[w]))
    
    # Vehicle requirements (simplified: 1 vehicle per 3000 units demand)
    for w in warehouses:
        model.add_component(f'vehicles_{w}',
            pyo.Constraint(expr=model.v[w] >= 
                              sum(zone_demand[z] * model.x[w,z] for z in zones) / 3000))
    
    # Constraint-based limits
    if received_params.max_delivery_time:
        for w in warehouses:
            for z in zones:
                if delivery_times[w,z] > received_params.max_delivery_time:
                    model.add_component(f'time_limit_{w}_{z}',
                        pyo.Constraint(expr=model.x[w,z] == 0))
    
    if received_params.max_vehicles_per_warehouse:
        for w in warehouses:
            model.add_component(f'fleet_limit_{w}',
                pyo.Constraint(expr=model.v[w] <= received_params.max_vehicles_per_warehouse))
    
    if received_params.min_service_coverage:
        model.coverage_constraint = pyo.Constraint(
            expr=sum(model.x[w,z] for w in warehouses for z in zones) >= 
                 received_params.min_service_coverage * len(zones))
    
    # Solve
    solver = pyo.SolverFactory('appsi_highs')
    result = solver.solve(model)
    
    # Extract results
    is_feasible = result.solver.termination_condition == pyo.TerminationCondition.optimal
    
    if is_feasible:
        warehouse_opening = {w: int(pyo.value(model.y[w])) for w in warehouses}
        zone_assignments = {z: next((w for w in warehouses if pyo.value(model.x[w,z]) > 0.5), None) 
                           for z in zones}
        vehicle_allocation = {w: int(pyo.value(model.v[w])) for w in warehouses if pyo.value(model.y[w]) > 0.5}
        
        # Calculate metrics
        total_cost = (sum(warehouse_data[w]['fixed'] * pyo.value(model.y[w]) for w in warehouses) +
                     sum(50000 * pyo.value(model.v[w]) for w in warehouses) +
                     sum(delivery_times[w,z] * zone_demand[z] * 2 * pyo.value(model.x[w,z]) 
                         for w in warehouses for z in zones))
        
        served_zones = sum(1 for z in zones if zone_assignments[z] is not None)
        service_coverage = served_zones / len(zones)
        
        if served_zones > 0:
            avg_delivery_time = sum(delivery_times[zone_assignments[z], z] 
                                  for z in zones if zone_assignments[z] is not None) / served_zones
        else:
            avg_delivery_time = 999.0
    else:
        warehouse_opening = {}
        zone_assignments = {}
        vehicle_allocation = {}
        total_cost = 999_999_999.0
        avg_delivery_time = 999.0
        service_coverage = 0.0
    
    return OutputResults(
        warehouse_opening=warehouse_opening,
        zone_assignments=zone_assignments,
        vehicle_allocation=vehicle_allocation,
        total_cost=round(total_cost, 2),
        avg_delivery_time=round(avg_delivery_time, 2),
        service_coverage=round(service_coverage, 2),
        is_feasible=is_feasible
    )


# --- FastAPI Endpoint ---
@app.post("/launch_network", response_model=SolverResponse)
async def launch_network(params: LaunchParamsNetwork) -> SolverResponse:
    """
    Endpoint for the AI agent to call the logistics optimization solver.
    """
    try:
        results = solve_optimization_problem(params)
        
        scenario_name = params.objective if params.objective else "Default Run"
        if not results.is_feasible:
             scenario_name += " (Infeasible)"

        return SolverResponse(
            input_params=params,
            output_results=results,
            scenario_name=scenario_name
        )
    except Exception as e:
        print(f"Solver Error: {e}")
        raise HTTPException(status_code=500, detail=f"Solver failed: {str(e)}")

# To run the FastAPI server: uvicorn app.solver_service:app --reload --port 8000