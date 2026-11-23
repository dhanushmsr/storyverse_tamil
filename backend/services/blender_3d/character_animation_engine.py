"""
=============================================================================
StoryVerse Tamil — Character Animation & NLA Blending Engine
=============================================================================
Defines procedural bone animations and action generators for Velu & Stella:
- Multi-track NLA blending (Base Locomotion, Gesture, Head tracking, Lip-sync)
- Velu Actions: Idle_Breathe, Hold_TeaGlass, Point, Doubt_Scratch, Shock, Laugh
- Stella Actions: Float_Bobbing, Turn_To_Velu, Explain_Warm, Wave_Hello, Glow_Pulse
- Keyframe generation for export to Blender bpy animation tracks
=============================================================================
"""

import math
from typing import Dict, Any, List, Optional


class CharacterAnimationEngine:
    """
    Constructs procedural keyframes for Velu & Stella armatures.
    Outputs action definitions ready for Blender NLA tracks.
    """

    def __init__(self, fps: int = 30):
        self.fps = fps

    def get_velu_idle_keyframes(self, duration_frames: int = 60) -> Dict[str, List[Dict[str, Any]]]:
        """
        Generates breathing and micro-movement keyframes for Velu's spine and arms.
        """
        tracks = {"Spine": [], "UpperArm_R": [], "Forearm_R": [], "Hand_R": []}
        for frame in range(0, duration_frames + 1, 5):
            t = (frame / self.fps) * 2.0 * math.pi
            # Subtle breathing cycle (period = 2.0s)
            chest_pitch = 0.03 * math.sin(t)
            tracks["Spine"].append({
                "frame": frame,
                "rotation_euler": (chest_pitch, 0.0, 0.0),
                "location": (0.0, 0.0, 0.01 * math.sin(t))
            })
            # Right arm relaxed or holding tea glass
            tracks["UpperArm_R"].append({
                "frame": frame,
                "rotation_euler": (0.15 + 0.02 * math.sin(t), -0.05, 0.10)
            })
            tracks["Forearm_R"].append({
                "frame": frame,
                "rotation_euler": (0.45 + 0.03 * math.sin(t), 0.0, 0.0)
            })
        return tracks

    def get_velu_gesture_keyframes(self, gesture_name: str, start_frame: int, duration_frames: int = 40) -> Dict[str, List[Dict[str, Any]]]:
        """
        Generates gesture keyframe overlays for Velu (pointing, doubt, shock, tea glass sip).
        """
        tracks = {"Spine": [], "UpperArm_R": [], "Forearm_R": [], "Head": []}
        
        if gesture_name == "point_emphasis":
            # Raises right index finger up to emphasize a point
            mid_frame = start_frame + int(duration_frames * 0.4)
            end_frame = start_frame + duration_frames
            tracks["UpperArm_R"] = [
                {"frame": start_frame, "rotation_euler": (0.2, 0.0, 0.1)},
                {"frame": mid_frame, "rotation_euler": (0.85, 0.0, 0.35)},
                {"frame": end_frame, "rotation_euler": (0.2, 0.0, 0.1)}
            ]
            tracks["Forearm_R"] = [
                {"frame": start_frame, "rotation_euler": (0.4, 0.0, 0.0)},
                {"frame": mid_frame, "rotation_euler": (1.10, 0.0, 0.15)},
                {"frame": end_frame, "rotation_euler": (0.4, 0.0, 0.0)}
            ]
        elif gesture_name == "puzzled_doubt":
            # Tilts head, scratches chin/puzzled
            mid_frame = start_frame + int(duration_frames * 0.5)
            end_frame = start_frame + duration_frames
            tracks["Head"] = [
                {"frame": start_frame, "rotation_euler": (0.0, 0.0, 0.0)},
                {"frame": mid_frame, "rotation_euler": (0.1, -0.22, 0.15)},  # Head tilt
                {"frame": end_frame, "rotation_euler": (0.0, 0.0, 0.0)}
            ]
            tracks["UpperArm_R"] = [
                {"frame": start_frame, "rotation_euler": (0.2, 0.0, 0.1)},
                {"frame": mid_frame, "rotation_euler": (0.95, -0.2, 0.4)},
                {"frame": end_frame, "rotation_euler": (0.2, 0.0, 0.1)}
            ]
        elif gesture_name == "shock_surprise":
            # Jerks back with wide eyes
            recoil_frame = start_frame + 12
            end_frame = start_frame + duration_frames
            tracks["Spine"] = [
                {"frame": start_frame, "rotation_euler": (0.0, 0.0, 0.0)},
                {"frame": recoil_frame, "rotation_euler": (-0.18, 0.0, 0.0)},
                {"frame": end_frame, "rotation_euler": (0.0, 0.0, 0.0)}
            ]
            tracks["Head"] = [
                {"frame": start_frame, "rotation_euler": (0.0, 0.0, 0.0)},
                {"frame": recoil_frame, "rotation_euler": (0.20, 0.0, 0.0)},
                {"frame": end_frame, "rotation_euler": (0.0, 0.0, 0.0)}
            ]

        return tracks

    def get_stella_floating_keyframes(self, duration_frames: int = 60, base_z: float = 1.45) -> Dict[str, List[Dict[str, Any]]]:
        """
        Generates continuous floating and vertical bobbing curves for Stella.
        """
        tracks = {"Star_Center": []}
        for frame in range(0, duration_frames + 1, 4):
            t = (frame / self.fps) * 2.0 * math.pi * 0.8  # ~1.25s bob cycle
            z_offset = 0.08 * math.sin(t)
            tilt_x = 0.04 * math.cos(t)
            tracks["Star_Center"].append({
                "frame": frame,
                "location": (0.0, 0.0, base_z + z_offset),
                "rotation_euler": (tilt_x, 0.0, 0.0)
            })
        return tracks

    def get_stella_gesture_keyframes(self, gesture_name: str, start_frame: int, duration_frames: int = 40) -> Dict[str, List[Dict[str, Any]]]:
        """
        Generates Stella gestures: explaining, waving, spin.
        """
        tracks = {"Point_Left": [], "Point_Right": [], "Star_Center": []}
        
        if gesture_name == "explain_warm":
            # Outward welcoming gesture with star points
            mid_frame = start_frame + int(duration_frames * 0.5)
            end_frame = start_frame + duration_frames
            tracks["Point_Left"] = [
                {"frame": start_frame, "rotation_euler": (0, 0, 0)},
                {"frame": mid_frame, "rotation_euler": (0.2, 0.0, -0.35)},
                {"frame": end_frame, "rotation_euler": (0, 0, 0)}
            ]
            tracks["Point_Right"] = [
                {"frame": start_frame, "rotation_euler": (0, 0, 0)},
                {"frame": mid_frame, "rotation_euler": (0.2, 0.0, 0.35)},
                {"frame": end_frame, "rotation_euler": (0, 0, 0)}
            ]
        elif gesture_name == "wave_hello":
            # Waving left star point
            tracks["Point_Left"] = []
            for f in range(start_frame, start_frame + duration_frames + 1, 6):
                wave_t = ((f - start_frame) / self.fps) * 4.0 * math.pi
                tracks["Point_Left"].append({
                    "frame": f,
                    "rotation_euler": (0.0, 0.0, 0.45 * math.sin(wave_t))
                })

        return tracks
