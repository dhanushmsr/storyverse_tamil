# StoryVerse Tamil — Animation Library & Action Specification

## 1. Overview
The StoryVerse Tamil 3D animation library consists of modular, reusable skeletal and shape-key **Actions** that can be blended dynamically using Blender's **Non-Linear Animation (NLA)** system. Characters never stand stiffly like statues; even while listening, they exhibit organic micro-movements, eye blinks, weight shifts, and subtle head tilts.

All actions are authored at **30 FPS** and loop seamlessly where applicable.

---

## 2. Velu Action Library (`ACT_Velu_*`)

| Action Name | Type | Frame Count | Description |
| :--- | :--- | :---: | :--- |
| `ACT_Velu_Idle_Breathe` | Loop | 60 | Subtle chest rise and fall, gentle weight shift between feet, natural finger curl. |
| `ACT_Velu_Walk_Forward` | Loop | 30 | Grounded, natural rural stride with lungi sway and balanced arm swing. |
| `ACT_Velu_Look_At_Stella` | Layer | 24 | Head turns smoothly 25° upward and to the side, eyes track Stella's floating height. |
| `ACT_Velu_Hold_TeaGlass` | Pose/Layer| Static/15 | Right hand cups a traditional South Indian glass tumbler at chest height. |
| `ACT_Velu_Sip_Tea` | Clip | 45 | Brings tea glass to mouth, tilts head back slightly, sips, and lowers glass with satisfaction. |
| `ACT_Velu_Raise_One_Finger` | Clip | 30 | Raises right index finger emphatically ("ஒரு முக்கியமான விஷயம்!"). |
| `ACT_Velu_Puzzled_Doubt` | Clip | 40 | Scratches chin, tilts head, raises left eyebrow in signature skeptical look. |
| `ACT_Velu_Shocked_Surprise`| Clip | 35 | Upper body jerks back slightly, eyes widen, mouth opens, hands lift outward in shock. |
| `ACT_Velu_Laugh_Hearty` | Loop | 40 | Shoulders bounce with warm village chuckling, mouth smiles wide. |
| `ACT_Velu_Sit_TeaBench` | Pose/Loop | 60 | Natural seated posture on a wooden village tea-shop bench, leaning forward slightly. |
| `ACT_Velu_Blink_Natural` | Trigger | 10 | Rapid 3-frame eyelid closure with 7-frame soft recovery; randomized every 2.5–4.5s. |

---

## 3. Stella Action Library (`ACT_Stella_*`)

| Action Name | Type | Frame Count | Description |
| :--- | :--- | :---: | :--- |
| `ACT_Stella_Float_Bobbing`| Loop | 48 | Smooth vertical sinusoidal hover ($\Delta y = \pm 0.12\text{m}$) with slight tilt. |
| `ACT_Stella_Turn_To_Velu` | Layer | 20 | Rotates body to directly face Velu, leaning forward attentively. |
| `ACT_Stella_Explain_Warm` | Loop | 45 | Horizontal star points gesture gracefully outward like hands explaining a concept. |
| `ACT_Stella_Wave_Hello` | Clip | 36 | Left star point wiggles rhythmically in a cheerful, energetic greeting wave. |
| `ACT_Stella_Giggle_Delight`| Loop | 30 | Vertical bobbing frequency doubles, body performs a joyful 360° corkscrew spin. |
| `ACT_Stella_Surprised_Spin`| Clip | 25 | Quick backward recoil followed by an expressive 180° twist with wide eyes. |
| `ACT_Stella_Glow_Pulse` | Procedural| 30 | Emission shader intensity pulses from 0.2 to 0.7 to emphasize key financial lessons. |
| `ACT_Stella_Blink_Playful` | Trigger | 8 | Charming simultaneous double blink. |

---

## 4. Multi-Track NLA Blending Hierarchy

Blender's Non-Linear Animation (NLA) pipeline organizes character animation into 4 independent, concurrent tracks:

```
[Character Rig NLA Stack]
 ├── Track 4: Facial / Viseme Lip-Sync (Shape keys driven by Tamil audio timing)
 ├── Track 3: Upper-Body Gesture Track (Pointing, tea glass holding, laughing)
 ├── Track 2: Head & Eye Look-At Constraint (Targeting conversing partner)
 └── Track 1: Base Locomotion / Idle (Breathing, seated pose, walking loop)
```

### Blending Rules:
1. **Additive Blending**: Hand gestures and head turns are added on top of the base breathing cycle without causing bone snapping.
2. **Transition Blends**: Every transition uses a 4-to-6 frame smooth spline interpolation (`Blend In / Blend Out`) to ensure buttery-smooth motion.
3. **Conversational Listening Behavior**:
   - When **Velu speaks**: Velu's Track 4 (Visemes) is active. Stella enters `ACT_Stella_Float_Bobbing` with gentle nods (`ACT_Stella_Explain_Warm` or nodding) and active eye contact.
   - When **Stella speaks**: Stella's Track 4 (Visemes) is active. Velu's mouth remains closed; his head tilts attentively, blinking and holding his tea glass.

---

## 5. Lip-Sync & Viseme Mapping Engine

The Lip-Sync Engine translates spoken Tamil into 6 primary shape keys:

| Viseme Key | Shape Key Target | Tamil Phonemes / Sounds | Mouth Shape |
| :---: | :--- | :--- | :--- |
| **A** | `jaw_open` | அ, ஆ, ஐ (a, aa, ai) | Wide vertical mouth opening |
| **O** | `mouth_pucker` | ஒ, ஓ, ஔ, உ, ஊ (o, oo, u, uu) | Circular forward lip purse |
| **E** | `mouth_wide` | இ, ஈ, எ, ஏ (i, ii, e, ee) | Horizontal lip stretch |
| **M** | `mouth_closed_tight`| ம், ப், வ் (m, p, b, v) | Closed lips pressed together |
| **T** | `jaw_open` (0.35) | த், ட், க், ர், ல் (t, d, k, r, l) | Slightly parted teeth and lips |
| **Rest** | `Basis` | Pauses, silence, breath stops | Relaxed natural resting mouth |

During dialogue playback, the engine creates keyframes directly on the mesh's shape key values (`0.0` to `1.0`), smoothly interpolated using Bezier tangents.
