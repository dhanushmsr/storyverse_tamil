---
name: realistic-tamil-film-studio
description: >-
  Professional photorealistic video-production studio for generating Tamil Tech Talk
  Instagram Reels (1080x1920, 9:16, 30 FPS). Follow this skill whenever the user asks to
  generate, script, produce, voice, animate, or export an episode of Tamil Tech Talk featuring
  fixed hosts Arun and Karthik in a modern Indian IT office setting across technical education,
  office comedy, developer humor, workplace realities, and tech developments.
---

# Realistic Tamil Film Studio: Tamil Tech Talk

This skill defines the complete, production-grade video generation workflow for **Tamil Tech Talk**—a photorealistic, cinematic vertical video series (Instagram Reels / YouTube Shorts) featuring fixed hosts **Arun** and **Karthik** in natural conversational Tamil (Tanglish).

The Antigravity agent **MUST** follow this workflow whenever asked to create, write, generate, or assemble a Tamil Tech Talk episode.

---

## 1. Permanent Character Identities (Strictly Preserved)

The two fixed hosts must **NEVER** change identities, wardrobe, or faces between episodes. Always use the existing visual reference images already stored in the workspace:

| Character | Role & Persona | Visual Specifications | Reference Image Path | Vocal Engine & Profile |
| :--- | :--- | :--- | :--- | :--- |
| **Arun** | Junior Developer, curious, energetic, animated, asks everyday questions | 24yo South Indian male, medium-brown warm skin, short textured black hair with fade, **strictly clean-shaven**, expressive dark brown eyes. Wearing fitted **navy-blue casual button-up shirt** (sleeves rolled to forearms) and black trousers. | [arun_reference.jpg](file:///c:/Users/User/Desktop/storyverse_tamil/assets/characters/arun_reference.jpg) | `edge-tts`: `ta-IN-ValluvarNeural` (`pitch="+2Hz"`, `rate="+4%"`) |
| **Karthik** | Senior Tech Lead / Architect, calm, grounded, mentor vibe, sharp witty punchlines | 26yo South Indian male, medium-brown warm skin, neatly styled black hair parted to side, **neatly trimmed light black beard and moustache** along jawline. Wearing stylish **mustard-yellow hoodie** over dark inner shirt, dark indigo jeans. | [karthik_reference.jpg](file:///c:/Users/User/Desktop/storyverse_tamil/assets/characters/karthik_reference.jpg) | `edge-tts`: `ta-IN-ValluvarNeural` (`pitch="-4Hz"`, `rate="-2%"`) |
| **Two-Shot** | Arun & Karthik side-by-side | Both characters together at modern IT developer station. | [twoshot_reference.jpg](file:///c:/Users/User/Desktop/storyverse_tamil/assets/characters/twoshot_reference.jpg) | Both voices mixed cleanly |

> [!CAUTION]
> **NEVER generate replacement character portraits if these reference images exist.** Always reuse the existing reference images in `assets/characters/`.

---

## 2. Expanded Content Categories & Matching

While Arun and Karthik primarily specialize in tech and workplace life, the Film Studio supports a broad range of relatable categories:

1. **Technical Education & Programming**: Cloud, DevOps, AI, Python, System Design, Web Dev, Databases.
2. **Developer Humour & Comedy**: Production bugs on Friday evening, Git merge disasters, client requirement changes, QA testing edge cases.
3. **Office & Workplace Experiences**: Standup comedy, appraisal meetings, work-from-home vs office, coffee break chats, toxic boss vs good mentor.
4. **Friendship, Career & Mentorship**: Overcoming imposter syndrome, asking for salary hikes, junior dev struggles, true friendship in tech.
5. **Science, Global Tech & Emerging AI**: Quantum computing, humanoid robots, space tech, new AI breakthroughs.

> [!NOTE]
> When the user requests topics outside IT (e.g. general life lessons, relationships, moral tales), the Film Studio can handle it if explicitly requested, but it will maintain Arun and Karthik in their realistic conversational dynamic.

---

## 3. Storytelling Quality & Conversational Rules

Every episode must feel like a real conversation, **never a dry lecture**:
- **Strong Opening Hook (0–3s)**: Arun opens with a sudden relatable question, light panic, or comedic dilemma (e.g. *"மச்சான், Friday 5 PM-க்கு deploy பண்றது கொலையா தற்கொலையாடா?"*).
- **Natural Banter & Rapid Handoffs**: Characters exchange lines every 3 to 6 seconds; avoid long monologues.
- **Punchlines & Humor**: Natural comedic punchlines in Tanglish when the topic calls for humor.
- **Genuine Emotion**: Authentic empathy when discussing burnout or career dilemmas.
- **Conversational Spoken Tamil (Tanglish)**: Strictly no textbook Tamil (no "கணினி", no "வலைப்பின்னல்"). Use everyday Chennai/Bengaluru IT vernacular (*"Code review"*, *"Deploy"*, *"Bug"*, *"Sprint"*).

---

## 4. Topic History & Daily Diversity

To avoid repetitive content, the agent must check and update `config/topic_history.json`:
1. **Never repeat recent topics**: Check `config/topic_history.json` before scripting.
2. **Alternate content flavors**: Alternate between tech explainers, workplace comedy, career motivation, and emerging tech news.
3. **Avoid repeating punchlines or dialogue hooks**: Each episode must feature a unique perspective and memorable ending.
4. **Log every completed episode**: Execute `scripts/topic_manager.py` or append to `config/topic_history.json` upon export.

---

## 5. Film Studio Production & Export Standards

| Specification | Requirement |
| :--- | :--- |
| **Resolution** | **1080 × 1920 (9:16 Vertical Reel)** |
| **Framerate** | 30.00 FPS |
| **Video Codec** | H.264 / AVC (`yuv420p`, CRF: 19) |
| **Audio Codec** | AAC (Stereo, 48,000 Hz, 192 kbps, EBU R128 `-16 LUFS`) |
| **Camera Motion** | Subtle cinematic 9:16 dolly push-in and push-out (`zoompan`) |
| **Subtitles** | **BURNED into safe zone (`Y: 1350px – 1650px`)** with high-contrast font (white text, black border, subtle shadow) |
| **Clean Output** | No watermark, no cartoon/anime styles, photorealistic human textures |

---

## 6. How to Invoke this Skill

Whenever prompted with:
- *"Generate an episode of Tamil Tech Talk about [Topic]"*
- *"Create a funny office reel with Arun and Karthik"*
- *"Produce a Tamil Tech Talk on Git merge conflicts in 30 seconds"*

The agent will:
1. Verify topic freshness in `config/topic_history.json`.
2. Generate conversational Tamil dialogue using [episode-template.json](./resources/episode-template.json).
3. Synthesize distinct audio stems for Arun and Karthik.
4. Render 1080x1920 video with dynamic camera moves and **burned-in Tamil subtitles**.
5. Log the episode and deliver the final MP4.
