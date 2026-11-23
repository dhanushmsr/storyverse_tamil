# Quality Assurance & Pre-Export Checklist
## 9-Point Verification Standard for Tamil Tech Talk Reels

Before exporting and delivering any video episode, the Antigravity agent must evaluate the production against this strict checklist.

---

### The 9-Point Quality Standard

| # | Inspection Category | Strict Acceptance Criteria | Pass / Fail Rule |
| :---: | :--- | :--- | :--- |
| **1** | **Character Identity & Face Consistency** | Arun: 24yo, medium-brown, clean-shaven, navy-blue shirt.<br/>Karthik: 26yo, medium-brown, trimmed beard, mustard-yellow hoodie.<br/>Always use the existing reference portraits in `assets/characters/`. | **CRITICAL FAIL** if hair, facial hair, or wardrobe changes. |
| **2** | **Photorealism & Anti-Cartoon** | Natural human skin pores, specular light catchlights on eyes, realistic shadows, clothing folds. No 3D cartoon, Disney/Pixar, anime, or plastic doll sheen. | **CRITICAL FAIL** if characters look animated or plastic. |
| **3** | **Spoken Tamil Cadence (Tanglish)** | Natural conversational spoken Tamil with modern tech/office terms in English. No formal classical/textbook Tamil (e.g. no "வலைப்பின்னல்"). Natural sentence flow ("மச்சான்", "பாருடா", "Simple-ஆ சொல்லணும்னா"). | **FAIL** if formal textbook Tamil is used. |
| **4** | **Vocal Distinction & Emotion** | Arun has energetic, slightly higher-pitched, curious tone (+2Hz, +4%). Karthik has grounded, deeper, calmer mentor tone (-4Hz, -2%). Distinct vocal personas. | **FAIL** if both sound identical or robotic. |
| **5** | **Topic Diversity & Freshness** | Checked against `config/topic_history.json`. Must not repeat recently used topics, dialogue structures, punchlines, or story plots. | **FAIL** if topic or punchline is duplicated. |
| **6** | **Camera & Scene Dynamics** | Meaningful camera movements: slow push-in, subtle handheld breathing, OTS angles, rack focus. No static single-image slideshow. | **FAIL** if frame remains 100% motionless for >2s. |
| **7** | **Storytelling Quality & Relatability** | Feels like a real conversation, not a dry lecture. Strong opening hook, relatable situation, memorable ending. | **FAIL** if script sounds like a textbook recitation. |
| **8** | **Instagram Reels Specs (9:16)** | Exact resolution: 1080 × 1920 pixels. Framerate: 30 FPS. Video Codec: H.264 (YUV420p). Audio Codec: AAC (192 kbps, 48kHz, stereo). Clean MP4 container. | **CRITICAL FAIL** if black bars, wrong aspect ratio, or wrong codec. |
| **9** | **Tamil Subtitles Burned in Safe Zone** | High-contrast Tamil/Tanglish subtitles burned into the Instagram Reels safe zone (`Y: 1350px – 1650px`) so they are clearly legible on mobile screens without UI overlap. | **FAIL** if subtitles are missing or covered by reel UI. |

---

### Pre-Export Evaluation Protocol
1. Check `config/topic_history.json` to verify genre rotation and prevent topic repetition.
2. Render audio stems and verify loudness (-16 LUFS) and distinct voice tunings.
3. Verify video output has burned Tamil subtitles in safe zone and dynamic camera motion.
4. Log the completed episode to `config/topic_history.json`.
