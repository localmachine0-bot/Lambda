from typing import Optional
from src.rotor.rotor_intent import RotorIntents

class ThrottleMapper:
    """
    Maps throttle input (0.0 to 1.0) to thrust_cmd for 8 rotors.
    Applies roll/pitch/yaw intents to the outer group of rotors only.
    
    Physical Rotor Index Mapping (Lambda 8-Rotor Tandem-Wing):
    The aircraft has two wings (Front and Rear), each with 4 rotors.
    Indices are assigned as follows:
    
    Front Wing (Left to Right):
    - 0: Front-Left-Outer (FLO)
    - 1: Front-Right-Outer (FRO)
    - 2: Front-Left-Inner (FLI)
    - 3: Front-Right-Inner (FRI)
    
    Rear Wing (Left to Right):
    - 6: Rear-Left-Outer (RLO)
    - 7: Rear-Right-Outer (RRO)
    - 4: Rear-Left-Inner (RLI)
    - 5: Rear-Right-Inner (RRI)
    
    Group Definitions:
    - Outer Group: 0, 1, 6, 7 (Used for attitude control: Roll, Pitch, Yaw)
    - Inner Group: 2, 3, 4, 5 (Used ONLY for vertical thrust, ignores attitude intents)
    
    Phase 3 Requirement: Inner group (2, 3, 4, 5) does NOT react to attitude control intents.
    They only respond to throttle input for vertical thrust.
    
    Phase 4 Requirement: All tilt_deg must be 90.0.
    Phase 6 Requirement: Outer tilt_deg = 0.
    
    Phase 8 (THRUST): In THRUST phase, the primary focus is on thrust generation.
    Attitude intents are ignored, and thrust is distributed uniformly to all rotors.
    All rotors are set to vertical tilt (90 degrees) for maximum VTOL thrust efficiency.
    
    Phase 14 Requirement: Inner tilt_deg = 0.
    """
    
    # Define rotor indices for clarity
    OUTER_GROUP = [0, 1, 6, 7]
    INNER_GROUP = [2, 3, 4, 5]
    
    # Specific indices for moment application
    LEFT_OUTER = [0, 6]
    RIGHT_OUTER = [1, 7]
    FRONT_OUTER = [0, 1]
    REAR_OUTER = [6, 7]

    def __init__(self, max_thrust: float = 10.0, moment_gain: float = 1.0):
        """
        Initialize the ThrottleMapper.
        
        Args:
            max_thrust: The maximum thrust command when throttle is 1.0.
            moment_gain: Gain factor for applying roll/pitch/yaw intents.
        """
        self.max_thrust = max_thrust
        self.moment_gain = moment_gain
        self.current_phase = "IDLE"  # Default phase

    def set_phase(self, phase: str):
        """
        Set the current flight phase.
        
        Args:
            phase: The flight phase (e.g., 'THRUST', 'IDLE', 'TRANSITION').
        """
        self.current_phase = phase

    def map_throttle_to_thrust(self, throttle: float, current_intents: Optional[RotorIntents] = None) -> RotorIntents:
        """
        Calculate new rotor intents based on throttle input and roll/pitch/yaw intents.
        
        Args:
            throttle: Throttle input between 0.0 and 1.0.
            current_intents: Current rotor intents (optional, for stateful logic if needed).
            
        Returns:
            New RotorIntents with updated thrust_cmd values.
        """
        # Clamp throttle to valid range
        throttle = max(0.0, min(1.0, throttle))
        
        # Calculate target thrust
        target_thrust = throttle * self.max_thrust
        
        # Create new intents with the calculated thrust
        new_intents = RotorIntents()
        
        # Initialize all rotors to base target_thrust
        for i in range(8):
            new_intents.rotors[i].thrust_cmd = target_thrust
            new_intents.rotors[i].roll_intent = 0.0
            new_intents.rotors[i].pitch_intent = 0.0
            new_intents.rotors[i].yaw_intent = 0.0
            
        # Phase-specific tilt and intent handling
        if self.current_phase == "THRUST":
            # In THRUST phase, all rotors are vertical for maximum VTOL thrust
            for i in range(8):
                new_intents.rotors[i].tilt_deg = 90.0
            # Attitude intents are ignored in THRUST phase
            return new_intents
        
        # For non-THRUST phases, apply tilt based on rotor group
        for i in range(8):
            if i in self.OUTER_GROUP:
                new_intents.rotors[i].tilt_deg = 0.0
            else:
                # Phase 14: Inner tilt_deg = 0
                new_intents.rotors[i].tilt_deg = 0.0
                
        # If no current intents, return the base configuration
        if not current_intents:
            return new_intents
            
        # Extract intent values from the first rotor (assuming uniform intent across rotors for the command)
        roll_intent = current_intents.rotors[0].roll_intent * self.moment_gain
        pitch_intent = current_intents.rotors[0].pitch_intent * self.moment_gain
        yaw_intent = current_intents.rotors[0].yaw_intent * self.moment_gain
        
        # Apply Roll Intent to Outer Group ONLY (Left Outer vs Right Outer)
        # Left Outer: 0 (FLO), 6 (RLO)
        # Right Outer: 1 (FRO), 7 (RRO)
        # Inner Group (2, 3, 4, 5) is NOT affected by roll intent
        # Roll positive -> Right up, Left down (or vice versa depending on convention)
        # Assuming standard: Roll Right -> Right thrust up, Left thrust down
        for idx in self.LEFT_OUTER:
            new_intents.rotors[idx].thrust_cmd -= roll_intent
        for idx in self.RIGHT_OUTER:
            new_intents.rotors[idx].thrust_cmd += roll_intent
        
        # Apply Pitch Intent to Outer Group ONLY (Front Outer vs Rear Outer)
        # Front Outer: 0 (FLO), 1 (FRO)
        # Rear Outer: 6 (RLO), 7 (RRO)
        # Inner Group (2, 3, 4, 5) is NOT affected by pitch intent
        # Pitch positive -> Nose up -> Rear thrust up, Front thrust down
        for idx in self.FRONT_OUTER:
            new_intents.rotors[idx].thrust_cmd -= pitch_intent
        for idx in self.REAR_OUTER:
            new_intents.rotors[idx].thrust_cmd += pitch_intent
        
        # Apply Yaw Intent to Outer Group ONLY (Left Outer vs Right Outer)
        # Yaw positive -> Nose Right -> Left thrust up, Right thrust down (or vice versa)
        # Assuming standard: Yaw Right -> Left thrust up, Right thrust down
        # Inner Group (2, 3, 4, 5) is NOT affected by yaw intent
        for idx in self.LEFT_OUTER:
            new_intents.rotors[idx].thrust_cmd += yaw_intent
        for idx in self.RIGHT_OUTER:
            new_intents.rotors[idx].thrust_cmd -= yaw_intent
            
        return new_intents