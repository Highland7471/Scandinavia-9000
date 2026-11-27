"""Heat pump curve calculation engine"""
from dataclasses import dataclass
from typing import List, Optional
import math


@dataclass
class CurvePoint:
    """Single point on the heat pump curve (outdoor temp -> supply temp)"""
    outdoor_temp: float
    supply_temp: float


class HeatPumpCurveOptimizer:
    """Calculates optimal heat pump curve based on current conditions"""
    
    def __init__(self):
        # Base curve for Scandinavia 9000 (approximate values)
        # Maps outdoor temperature to supply temperature
        self.base_curve = {
            -20: 60,
            -15: 57,
            -10: 54,
            -5: 51,
            0: 48,
            5: 45,
            10: 42,
            15: 40,
            20: 38,
        }
    
    def calculate_optimal_curve(
        self,
        outdoor_temp: float,
        room_temps: List[float],
        target_room_temp: float,
        current_cop: Optional[float] = None,
        heating_demand: float = 1.0
    ) -> CurvePoint:
        """
        Calculate optimal supply temperature for current conditions.
        
        Args:
            outdoor_temp: Current outdoor temperature
            room_temps: List of room temperatures
            target_room_temp: Desired room temperature
            current_cop: Current coefficient of performance (efficiency)
            heating_demand: Heating demand factor (0-1)
        
        Returns:
            CurvePoint with recommended supply temperature
        """
        
        # Base supply temp from curve
        base_supply = self._interpolate_curve(outdoor_temp)
        
        # Calculate average room temperature deviation
        avg_room_temp = sum(room_temps) / len(room_temps) if room_temps else target_room_temp
        temp_deviation = target_room_temp - avg_room_temp
        
        # Adjust curve based on comfort (1°C deviation = ±3°C supply adjustment)
        comfort_adjustment = temp_deviation * 3
        
        # COP-based optimization (lower supply temp = higher COP)
        cop_adjustment = 0
        if current_cop is not None:
            # If COP is high, we can lower supply temp for better efficiency
            # Target COP ~4-5 for optimal balance
            if current_cop > 5:
                cop_adjustment = -2  # Lower supply temp
            elif current_cop < 3:
                cop_adjustment = 2   # Raise supply temp
        
        # Heating demand adjustment
        demand_adjustment = (heating_demand - 0.5) * 10
        
        # Calculate final supply temperature
        final_supply = base_supply + comfort_adjustment + cop_adjustment + demand_adjustment
        
        # Clamp to reasonable range (30-70°C)
        final_supply = max(30, min(70, final_supply))
        
        return CurvePoint(outdoor_temp, final_supply)
    
    def _interpolate_curve(self, outdoor_temp: float) -> float:
        """Linear interpolation of base curve"""
        
        temps = sorted(self.base_curve.keys())
        
        if outdoor_temp <= temps[0]:
            return self.base_curve[temps[0]]
        if outdoor_temp >= temps[-1]:
            return self.base_curve[temps[-1]]
        
        # Find surrounding points
        for i in range(len(temps) - 1):
            if temps[i] <= outdoor_temp < temps[i + 1]:
                x1, x2 = temps[i], temps[i + 1]
                y1, y2 = self.base_curve[x1], self.base_curve[x2]
                
                # Linear interpolation
                return y1 + (y2 - y1) * (outdoor_temp - x1) / (x2 - x1)
        
        return self.base_curve[temps[-1]]
    
    def calculate_efficiency_metrics(
        self,
        supply_temp: float,
        return_temp: float,
        outdoor_temp: float,
        power_input: float,
        power_output: float
    ) -> dict:
        """Calculate heat pump efficiency metrics"""
        
        # Coefficient of Performance
        cop = power_output / power_input if power_input > 0 else 0
        
        # Carnot efficiency (theoretical max)
        supply_kelvin = supply_temp + 273.15
        outdoor_kelvin = outdoor_temp + 273.15
        carnot_efficiency = supply_kelvin / (supply_kelvin - outdoor_kelvin) if supply_kelvin != outdoor_kelvin else 0
        
        # Actual efficiency ratio
        efficiency_ratio = (cop / carnot_efficiency) * 100 if carnot_efficiency > 0 else 0
        
        # Temperature lift
        lift = supply_temp - outdoor_temp
        
        return {
            "cop": round(cop, 2),
            "carnot_efficiency": round(carnot_efficiency, 2),
            "efficiency_ratio": round(efficiency_ratio, 1),
            "lift": round(lift, 1),
        }
