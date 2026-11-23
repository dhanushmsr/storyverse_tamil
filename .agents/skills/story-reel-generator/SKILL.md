---
name: story-reel-generator
description: >-
  Generates 30-second vertical (9:16, 1080x1920) explainer reel videos from any short story,
  moral tale, or two-character dialogue script in any language (e.g. Tamil, English).
  Features fixed hosts Velu (traditional man in checkered lungi) and Stella (living four-pointed
  star in blue pants) across comedy, moral life lessons, family, emotions, motivation, and interesting facts.
  Enforces clean visuals (NO burned-in subtitles) and broadcast audio normalization.
---

# Story Reel Generator (30s Vertical 9:16 Studio)

This skill provides a simple, modular, and portable pipeline to turn any daily story, life lesson, funny situation, family moment, or interesting fact into a **clean 30-second vertical explainer reel** (1080 × 1920, 30 FPS, H.264 MP4) with **NO burned-in subtitles**.

---

## 1. Permanent Character Identities (Strictly Preserved)

The two story hosts must **NEVER** change identities, wardrobe, or faces between episodes. Always use the existing visual reference images already stored in the workspace:

| Character | Role & Persona | Visual Specifications | Reference Image Path | Vocal Engine & Profile |
| :--- | :--- | :--- | :--- | :--- |
| **Person 1 (Velu)** | Traditional South Indian villager / common man, curious, doubtful, asks intuitive questions with one raised eyebrow | South Indian male, 35–40 years old, expressive facial features, wearing traditional colorful **cotton checkered lungi** (blue/green plaid pattern) tied at waist, **white inner sleeveless cotton banyan / t-shirt**. | [person_1_reference.jpg](file:///c:/Users/User/Desktop/storyverse_tamil/assets/characters/person_1_reference.jpg) | `edge-tts`: `ta-IN-ValluvarNeural` (`pitch="+1Hz"`, `rate="+2%"`) |
| **Person 2 (Stella)** | Living celestial guide / magical companion, warm, wise, lovely, glowing with kindness | Living anthropomorphic **four-pointed golden-yellow star character**, cute friendly face, big sparkling warm dark eyes, sweet reassuring smile, wearing little **dark blue pants** on bottom star points. Soft ambient glow. | [person_2_reference.jpg](file:///c:/Users/User/Desktop/storyverse_tamil/assets/characters/person_2_reference.jpg) | `edge-tts`: `ta-IN-PallaviNeural` (`pitch="+3Hz"`, `rate="+0%"`) |

> [!CAUTION]
> **NEVER generate replacement character portraits if these reference images exist.** Always reuse the existing reference images in `assets/characters/`. Never mix Velu & Stella with Arun & Karthik.

---

## 2. Expanded Content Categories & Matching

The Story Reel Generator primarily handles Velu and Stella's storytelling across broad life experiences:

1. **Life Lessons & Moral Stories**: Patience, honesty, hard work, kindness, the ripple effect of good deeds.
2. **Funny Conversations & Everyday Comedy**: Village gossip, funny misunderstandings, relatable daily dilemmas.
3. **Family, Parenting & Caring**: Respecting elders, childhood memories, sibling love, parental sacrifices.
4. **Love & Emotional Moments**: True affection, empathy, being there for someone in difficult times.
5. **Motivation & Confidence**: Overcoming fear of failure, starting small, consistency over perfection.
6. **Interesting Facts & General Knowledge**: Why stars twinkle, how birds navigate, mysteries of nature, historical trivia.
7. **Science & Future Wonders**: Everyday science explained simply through whimsical analogies.

---

## 3. Storytelling Quality & Conversational Rules

Every episode must feel like a real conversation, **never a dry lecture**:
- **Strong Opening Hook (0–3s)**: Velu starts with a genuine doubt, relatable dilemma, or funny observation (e.g. *"நட்சத்திர நண்பா, காக்காவுக்கு சோறு வைக்கிறதுக்கு பின்னாடி ஒரு அறிவியல் இருக்காமே, உண்மையா?"*).
- **Relatable Situations**: Ground the stories in everyday Indian life, home warmth, or village settings.
- **Tone Matching**:
  - Do **NOT** force comedy into deep emotional or family stories.
  - Do **NOT** force technical jargon into simple moral tales.
- **Natural Spoken Tamil & Tanglish**: Everyday conversational idioms (*"அப்டியா?"*, *"என்ன சொல்ற?"*, *"நிஜமாவா?"*, *"ஆச்சரியமா இருக்கே!"*).
- **Memorable Endings**: Leave the viewer with a warm feeling, smile, or reflective thought.

---

## 4. Daily Topic Diversity & History

To avoid repetitive stories, the agent must check and update `config/topic_history.json`:
1. **Rotate Categories**: Alternate between funny, lovely, educational, emotional, and informative content.
2. **Never repeat plots or examples**: Avoid using the same banyan seed or saving coin analogy repeatedly.
3. **Vary dialogue structure**: Switch who speaks first or introduce unexpected twists.
4. **Log every completed episode**: Register the episode in `config/topic_history.json`.

---

## 5. Story Reel Production & Export Standards

| Specification | Requirement |
| :--- | :--- |
| **Visual Presentation** | **Clean Footage: NO burned subtitles or captions in video frame** (preserves clean aesthetic for native platform auto-captions) |
| **Resolution** | **1080 × 1920 (9:16 Vertical Reel)** |
| **Framerate** | 30.00 FPS |
| **Video Codec** | H.264 / AVC (`yuv420p`, CRF: 19) |
| **Audio Processing** | **Silence Trimming** + EBU R128 Loudness Normalization (`loudnorm=I=-16:TP=-1.5:LRA=11`) |
| **Duration Sync** | Scene video length automatically locks to spoken audio duration (~30 seconds total) |
| **Camera Motion** | Subtle cinematic 9:16 zoompan (alternating zoom-in / zoom-out on scene cuts) |
| **Background Music** | Optional BGM ducked automatically to `-22 dB` under dialogue |

---

## 6. How to Invoke this Skill

Whenever prompted with:
- *"Using the story-reel-generator skill, turn this short story into a 30-second vertical reel."*
- *"Create an emotional family story reel with Velu and Stella."*
- *"Make a funny conversation reel about village gossip in 30 seconds."*

The agent will:
1. Verify topic freshness against `config/topic_history.json`.
2. Format the story into alternating dialogue between `person_1` (Velu) and `person_2` (Stella).
3. Synthesize clean voiceovers and normalize audio to `-16 LUFS`.
4. Render the 1080x1920 video with subtle zoompan motion and **no burned subtitles**.
5. Log the episode and export the final MP4.
