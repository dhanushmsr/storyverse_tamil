# Cinematography & Visual Production Guidelines
## Photorealistic 9:16 Vertical Video Standards

To ensure every episode of **Tamil Tech Talk** looks like a million-dollar cinematic production rather than an amateur AI animation, all scenes must follow these strict visual principles.

---

### 1. The Anti-Cartoon / Anti-Animation Rule
- **Zero Tolerance for Stylized Art**: Never produce anime, cartoonish 3D Pixar styles, hand-drawn sketches, or flat 2D graphics.
- **Physical Camera Simulation**: Prompts and rendering pipelines must simulate real high-end cinema glass (Arri Alexa Mini LF or Sony FX9 with 50mm or 85mm prime lenses at f/1.8 to f/2.8).
- **Realistic Human Micro-Details**:
  - Skin textures: Realistic pores, subtle forehead lines, sub-surface scattering (warm skin glow under light), fine peach fuzz, natural lip lines.
  - Eyes: Visible iris patterns, natural specular catchlights (reflection of the office light panels), natural moist sclera, realistic blink cycles (average 1 blink every 3–4 seconds).
  - Hands & Gestures: Clean 5-fingered hands with visible veins, knuckle skin folds, and natural relaxed wrist angles.

---

### 2. Environment: Modern Indian IT Office
Every episode is set in a believable, premium tech workspace (Bengaluru / Chennai / Hyderabad tech park aesthetic):

- **Key Environmental Elements**:
  - Open-plan glass partitions and acoustic wooden slat wall panelling.
  - Dual monitor developer desk setup with VS Code or terminal windows dimly visible on curved monitors in the background.
  - Soft green indoor potted plants (Monstera, Ficus, Snake plant) adding natural color depth.
  - Contemporary architectural office lighting: warm recessed LED strips, hanging minimalist ring pendant lights, soft neon/teal accent lighting.
  - Modern whiteboard or glass marker board with architectural block diagrams drawn in blue/black dry-erase marker.
- **Background Depth of Field**:
  - Backgrounds must always have creamy, natural bokeh (f/1.8 to f/2.2 depth of field). The background should feel alive (soft out-of-focus movement of distant coworkers or subtle LED blink on server racks), never a flat static wall.

---

### 3. Vertical 9:16 Framing & Composition
Instagram Reels require specialized vertical composition rules:

| Frame Zone | Pixel Range (1080 × 1920) | Safe Content Guidelines |
| :--- | :--- | :--- |
| **Top Safe Zone** | 0px – 250px | Keep free of key character faces; reserved for Reel UI, creator handle, and audio tags. |
| **Hero Focus Zone** | 350px – 1350px | **Primary Action Area**: Character eyes, expressive mouths, hand gestures, and technical diagram overlays. |
| **Subtitle Zone** | 1350px – 1650px | Clean area reserved for platform auto-captions (NO burned-in subtitles). |
| **Bottom UI Zone** | 1650px – 1920px | Avoid text; covered by Instagram reel caption, audio marquee, and interaction buttons. |

---

### 4. Camera Framing & Dynamic Movements
A static frame causes viewer drop-off within 2 seconds. Every scene must have purposeful cinematic camera motion:

1. **Medium Close-Up (MCU)**:
   - Frame from mid-chest to top of head. Ideal for conversational questions and punchy technical explanations.
   - Camera Motion: Slow push-in (dolly-in 3% zoom over 3 seconds) to intensify focus on key insight.
2. **Over-The-Shoulder (OTS)**:
   - Arun speaking looking across the shoulder of Karthik (or vice-versa), capturing real conversational depth.
   - Camera Motion: Gentle handheld micro-shake (realistic organic camera operator feel).
3. **Dutch / Profile Cutaway with Tech Overlay**:
   - 45-degree angle showing character pointing towards an illuminated floating holographic UI or screen explaining the concept (e.g. Docker container vs VM).
4. **Camera Motion Directives for AI Video Generators**:
   - `cinematic slow pan left`, `slow dolly zoom-in`, `subtle handheld camera breathing`, `rack focus from monitor to character face`.
   - Never use rapid chaotic shakes or morphing transitions.

---

### 5. Lighting & Color Grading
- **Key Light**: Soft directional 5600K diffused daylight on the character's key side at 45 degrees.
- **Fill Light**: Soft ambient 4000K fill on the shadow side maintaining a 2:1 cinematic contrast ratio.
- **Hair/Rim Light**: Crisp 6500K cool backlight on the shoulders and hair to cleanly isolate the dark hair from dark office backgrounds.
- **Color Grade**: Clean, modern corporate LUT with rich warm skin tones, deep navy blues, warm mustard yellows, and subdued background greens. Avoid oversaturated radioactive colors.
